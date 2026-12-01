"""Shared per-person evidence for webcam and video; conservative IMU binding."""
from dataclasses import dataclass, replace
import math

if __package__:
    from .fall_fusion import FallFusion
    from .learned_motion import MotionModel, TrackMotion
    from .posture_analyzer import analyze_posture, PostureAnalysis, PoseMotion, BodyDescent
    from .visual_motion import VisualMotion
else:
    from fall_fusion import FallFusion
    from learned_motion import MotionModel, TrackMotion
    from posture_analyzer import analyze_posture, PostureAnalysis, PoseMotion, BodyDescent
    from visual_motion import VisualMotion


@dataclass
class Track:
    number: int
    box: list
    seen: float
    fusion: FallFusion
    pose_motion: PoseMotion
    visual: VisualMotion
    descent: BodyDescent
    learned_motion: TrackMotion | None
    last_warning_at: float | None = None


def overlap(a, b):
    intersection = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    area_a, area_b = (a[2]-a[0])*(a[3]-a[1]), (b[2]-b[0])*(b[3]-b[1])
    return intersection / max(1, area_a+area_b-intersection)


class SceneAnalyzer:
    def __init__(self, args):
        self.args = args
        self.tracks = {}
        self.next_number = 1
        self.empty_fusion = self._fusion()
        self.imu_track = self.imu_visible_since = None
        self.motion_model = MotionModel.load() if getattr(args, "motion_model", "rules") == "learned" else None

    def _fusion(self):
        return FallFusion(self.args.impact_window, self.args.lying_hold,
                          self.args.recovery_hold, occlusion_grace=self.args.occlusion_grace,
                          lying_warning=self.args.lying_warning)

    def update(self, frame, boxes, keypoints, now, sensor=None):
        self.tracks = {n: t for n, t in self.tracks.items()
                       if now-t.seen <= 1.5}
        candidates = []
        for n, track in self.tracks.items():
            for i, box in enumerate(boxes):
                iou = overlap(track.box, box)
                distance = math.hypot((box[0]+box[2]-track.box[0]-track.box[2])/2,
                                      (box[1]+box[3]-track.box[1]-track.box[3])/2)
                height = max(1, track.box[3]-track.box[1])
                ratio = (box[3]-box[1])/height
                if iou >= .1 and distance < height*.6 and .3 <= ratio <= 3:
                    candidates.append((iou-distance/height*.1, n, i))
        matched, used = {}, set()
        for _, n, i in sorted(candidates, reverse=True):
            if n not in matched and i not in used:
                matched[n] = i
                used.add(i)
        for i, box in enumerate(boxes):
            if i not in used:
                n = self.next_number
                self.next_number += 1
                self.tracks[n] = Track(n, box, now, self._fusion(), PoseMotion(), VisualMotion(),
                                       BodyDescent(), TrackMotion() if self.motion_model is not None else None)
                matched[n] = i
        # Require a single visible track with no competing tracks in memory.
        assigned = None
        if sensor is not None and sensor.status in ('NORMAL', 'IMPACT') and len(self.tracks) == len(matched) == 1:
            assigned = next(iter(matched))
        if assigned != self.imu_track:
            self.imu_track = assigned
            self.imu_visible_since = now if assigned is not None else None
        results, labels, reasons = [], [], []
        shared = {}
        for n, track in self.tracks.items():
            i = matched.get(n)
            if i is None:
                pose = PostureAnalysis('UNKNOWN', reason='person not detected or occluded')
                visible_boxes = []
                points = None
            else:
                track.box, track.seen = boxes[i], now
                points = keypoints[i] if i < len(keypoints) else None
                pose = analyze_posture(points)
                visible_boxes = [boxes[i]]
                labels.append((n, boxes[i], pose.status))
            # Cropping at an image edge can swing the estimated torso abruptly.
            # Keep posture display, but do not interpret that swing as motion.
            motion_pose = pose
            if i is not None:
                x1, y1, x2, y2 = boxes[i][:4]
                h, w = frame.shape[:2]
                if x1 <= 3 or y1 <= 3 or x2 >= w-3 or y2 >= h*.92:
                    motion_pose = PostureAnalysis('UNKNOWN')
            active, event = track.pose_motion.update(motion_pose, now)
            flow_active, flow_event = track.visual.update(frame, visible_boxes, now, shared,
                                                         allow_warning=pose.status == 'UNKNOWN')
            descent_active, descent_event = track.descent.update(points, now)
            active, event = active or flow_active or descent_active, event or flow_event or descent_event
            reason = (f"Người #{n}: thân và hông hạ nhanh trong khi chân ít dịch chuyển; cần kiểm tra."
                      if descent_active else f"Người #{n}: vùng vừa theo dõi chuyển động xuống nhanh; có thể ngã/che khuất, cần kiểm tra."
                      if flow_active else f"Người #{n}: thân nghiêng nhanh; cần kiểm tra.")
            if track.learned_motion is not None:
                available, learned_active, learned_event = track.learned_motion.update(
                    self.motion_model, track.box, points, now)
                if available or learned_active:
                    active, event = learned_active, learned_event
                    reason = f"Người #{n}: chuyển động giống mẫu cảnh báo; cần kiểm tra."
                if event and track.last_warning_at is not None and now-track.last_warning_at < 1:
                    event = False
            if event:
                track.last_warning_at = now
                reasons.append(reason)
            sensor_status = 'VIDEO_ONLY'
            impact_at = None
            if sensor is not None:
                sensor_status = sensor.status if n == assigned or sensor.status == 'SENSOR_DISCONNECTED' else 'SENSOR_UNASSIGNED'
                if n == assigned and sensor.impact_at is not None and sensor.impact_at >= self.imu_visible_since:
                    impact_at = sensor.impact_at
            final = track.fusion.update(pose.status, sensor_status, now, impact_at)
            final = replace(final, reason=f"Người #{n}: {final.reason}", track_id=n)
            rank = (final.alert, final.status == 'FALL_DETECTED', final.warning, event, active, final.lying_seconds,
                    i is not None, (track.box[2]-track.box[0])*(track.box[3]-track.box[1]))
            results.append((rank, pose, final, active, event, reason))
        if not results:
            pose = PostureAnalysis('UNKNOWN', reason='person not detected or occluded')
            status = 'VIDEO_ONLY' if sensor is None else sensor.status
            return pose, self.empty_fusion.update('UNKNOWN', status, now), False, False, '', labels
        _, pose, final, active, _, reason = max(results, key=lambda item: item[0])
        warnings = [r[2] for r in results if r[2].warning]
        if warnings and not final.alert:
            reason = ' | '.join(result.reason for result in warnings)
            if len(warnings) == 1 and warnings[0].track_id == final.track_id:
                final = replace(final, warning=True, reason=reason)
            else:
                final = replace(final, warning=True, reason=reason, track_id=None,
                                impact_age=None, seconds_since_lying=None)
        return pose, final, any(r[3] for r in results), bool(reasons), ' | '.join(reasons) or reason, labels
