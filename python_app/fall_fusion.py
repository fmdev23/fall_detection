"""Confirm a fall from a timed impact and an observed posture transition."""
from dataclasses import dataclass
import math

if __package__:
    from .temporal_evidence import CONNECTED, EPSILON, TransitionEvidence
else:
    from temporal_evidence import CONNECTED, EPSILON, TransitionEvidence


@dataclass(frozen=True)
class FusionResult:
    status: str
    alert: bool = False
    warning: bool = False
    reason: str = ""
    lying_seconds: float = 0.0
    progress: float = 0.0
    impact_age: float | None = None
    track_id: int | None = None
    seconds_since_lying: float | None = None


class FallFusion:
    def __init__(self, impact_window=5.0, lying_hold=1.3, recovery_hold=2.0,
                 max_frame_gap=1.5, occlusion_grace=0.6, lying_warning=1.3):
        for value in (impact_window, lying_hold, recovery_hold, max_frame_gap,
                      occlusion_grace, lying_warning):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Fusion durations must be finite and positive")
        self.impact_window, self.lying_hold = impact_window, lying_hold
        self.recovery_hold, self.lying_warning = recovery_hold, lying_warning
        self.gap = min(max_frame_gap, occlusion_grace)
        self.transition = TransitionEvidence(pre_context=min(2.0, impact_window),
                                             settle_limit=min(1.0, lying_hold),
                                             gap=self.gap, stable_pose=.15)
        self.status = "NORMAL"
        self.last_time = self.recovery_since = self.upright_since = None
        self.previous_posture = self.confirming_edge = None
        self.warning_latched = False
        self.lying_seconds = self.confirm_seconds = 0.0

    def update(self, posture, sensor_status, now, impact_at=None):
        if not math.isfinite(now) or (self.last_time is not None and now < self.last_time):
            raise ValueError("Fusion timestamps must be finite and nondecreasing")
        dt = 0 if self.last_time is None else now - self.last_time
        if dt > self.gap + EPSILON:
            self.recovery_since = self.upright_since = None
            self.previous_posture = None
            dt = 0
        self.last_time = now

        self.transition.observe(posture, now)
        edge = self.transition.match(posture, sensor_status, now, impact_at, self.impact_window)
        if self.transition.onset is None or self.transition.onset == now:
            self.lying_seconds = 0.0
        if edge is None or self.confirming_edge != edge:
            self.confirm_seconds = 0.0
        if posture == self.previous_posture == "LYING" and self.transition.onset != now:
            self.lying_seconds += dt
            if edge is not None and self.confirming_edge == edge:
                self.confirm_seconds += dt
        self.confirming_edge = edge

        if posture == "UPRIGHT":
            if self.upright_since is None:
                self.upright_since = now
            if now-self.upright_since + EPSILON >= self.recovery_hold:
                self.warning_latched = False
        else:
            self.upright_since = None

        if posture == "UPRIGHT" and sensor_status in ("NORMAL", "VIDEO_ONLY"):
            if self.recovery_since is None:
                self.recovery_since = now
            if now-self.recovery_since + EPSILON >= self.recovery_hold:
                self.status = "NORMAL"
        else:
            self.recovery_since = None

        connected = sensor_status in CONNECTED
        if edge is not None:
            age = now - edge
        elif connected and impact_at is not None and math.isfinite(impact_at) and 0 <= now-impact_at <= self.impact_window:
            age = now - impact_at
        else:
            age = None
        alert = warning = False
        if self.status == "FALL_DETECTED":
            reason = "Đã cảnh báo. Đứng ổn định và sensor bình thường để tự phục hồi."
        elif (posture == "LYING" and edge is not None
              and self.confirm_seconds + EPSILON >= self.lying_hold):
            self.status = "FALL_DETECTED"
            alert = True
            reason = "Có chuyển tiếp vào tư thế nằm, impact đúng thời điểm và đủ thời gian quan sát."
        else:
            if posture != "UPRIGHT" or sensor_status not in ("NORMAL", "VIDEO_ONLY"):
                self.status = "SUSPICIOUS"
            if sensor_status == "SENSOR_UNASSIGNED":
                reason = "Cần đúng một người được theo dõi rõ để ghép IMU."
            elif posture == "UNKNOWN":
                reason = "Camera chưa thấy rõ tư thế. Không cộng thời gian nằm."
            elif posture == "LYING" and edge is not None:
                reason = f"Đã ghép impact với chuyển tiếp. Đang xác nhận nằm {self.confirm_seconds:.1f}/{self.lying_hold:.1f} giây."
            elif sensor_status == "VIDEO_ONLY":
                reason = "Video độc lập. Quan sát tư thế để cảnh báo nếu cần kiểm tra."
            elif posture == "LYING" and not connected:
                reason = "Đang nằm nhưng sensor mất kết nối."
            elif posture == "LYING":
                reason = "Đang nằm. Chưa có chuyển tiếp và impact phù hợp."
            elif sensor_status == "IMPACT":
                reason = "Sensor cao. Đang chờ bằng chứng chuyển tiếp tư thế."
            elif not connected:
                reason = "Không nhận được dữ liệu sensor mới. Kiểm tra Wokwi."
            elif self.status == "SUSPICIOUS":
                reason = "Đang chờ đứng và sensor bình thường ổn định để phục hồi."
            else:
                reason = "Tư thế thẳng và sensor bình thường."
            if (posture == "LYING" and self.lying_seconds + EPSILON >= self.lying_warning
                    and not self.warning_latched):
                warning = self.warning_latched = True
                reason = "Nằm kéo dài: cần kiểm tra người trong hình; chưa xác nhận té ngã."

        self.previous_posture = posture
        seconds_since_lying = None if self.transition.onset is None else now-self.transition.onset
        return FusionResult(self.status, alert, warning, reason, self.lying_seconds,
                            min(1, max(self.confirm_seconds/self.lying_hold,
                                       self.lying_seconds/self.lying_warning)), age,
                            seconds_since_lying=seconds_since_lying)
