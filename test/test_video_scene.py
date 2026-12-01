import unittest
import numpy as np
from python_app.scene_analyzer import SceneAnalyzer
from python_app.main import build_parser
from python_app.sensor_reader import SensorSnapshot


def points(lying=False):
    result = [[0, 0, 0] for _ in range(17)]
    for index, distance in ((5, 30), (11, 75), (13, 120)):
        result[index] = [distance, 60, .9] if lying else [60, distance, .9]
    return result


class VideoSceneTests(unittest.TestCase):
    def test_webcam_and_video_share_pose_warning_timing(self):
        timings = []
        for clock_origin, sensor in ((0, None), (1000, SensorSnapshot())):
            scene = SceneAnalyzer(build_parser().parse_args([]))
            frame = np.zeros((240, 320, 3), np.uint8)
            warnings = []
            for i in range(20):
                _, final, _, _, _, _ = scene.update(frame, [[20, 40, 150, 100, .9]],
                                                   [points(True)], clock_origin+i*.1, sensor)
                if final.warning:
                    warnings.append(i)
            timings.append(warnings)
        self.assertEqual(timings, [[13], [13]])

    def test_one_imu_never_confirms_fall_for_multiple_people(self):
        scene = SceneAnalyzer(build_parser().parse_args([]))
        frame = np.zeros((240, 320, 3), np.uint8)
        for i in range(25):
            _, final, _, _, _, _ = scene.update(frame, [[20, 40, 130, 100, .9], [170, 40, 290, 100, .9]],
                                               [points(True), points(True)], i*.1,
                                               SensorSnapshot('IMPACT', 3, 200))
            self.assertFalse(final.alert)
            self.assertNotEqual(final.status, 'FALL_DETECTED')

    def test_person_order_changes_do_not_mix_lying_timers(self):
        scene = SceneAnalyzer(build_parser().parse_args([]))
        image = np.zeros((240, 320, 3), np.uint8)
        upright, lying = [20, 20, 90, 150, .9], [170, 70, 290, 120, .9]
        warnings = []
        for i in range(20):
            boxes, keypoints = [upright, lying], [points(), points(True)]
            if i % 2:
                boxes.reverse();keypoints.reverse()
            _, final, _, _, _, _ = scene.update(image, boxes, keypoints, i*.1)
            if final.warning:
                warnings.append((i, final.reason))
        self.assertEqual(len(warnings), 1)
        self.assertEqual(warnings[0][0], 13)
        self.assertIn('#2', warnings[0][1])

    def test_new_person_cannot_inherit_previous_lying_hold(self):
        scene = SceneAnalyzer(build_parser().parse_args([]))
        image = np.zeros((240, 320, 3), np.uint8)
        for i in range(10):
            scene.update(image, [[20, 40, 100, 100, .9]], [points(True)], i*.1)
        for i in range(10, 20):
            _, final, _, _, _, _ = scene.update(image, [[200, 40, 290, 100, .9]], [points(True)], i*.1)
            self.assertFalse(final.warning)

    def test_lost_fall_track_expires_and_new_track_needs_new_impact(self):
        scene = SceneAnalyzer(build_parser().parse_args([]))
        frame = np.zeros((240, 320, 3), np.uint8)
        first = [20, 20, 150, 150, .9]
        for now in (0, .1, .2):
            current = SensorSnapshot('NORMAL', 1, 0, timestamp=now)
            scene.update(frame, [first], [points()], now, current)
        alerts = []
        for index in range(3, 19):
            now = index / 10
            current = SensorSnapshot('NORMAL', 1, 0, timestamp=now, impact_at=.3)
            alerts.append(scene.update(frame, [first], [points(True)], now, current)[1].alert)
        self.assertEqual(sum(alerts), 1)
        scene.update(frame, [], [], 3.4, current)
        self.assertFalse(scene.tracks)
        second = [170, 20, 310, 150, .9]
        for index in range(35, 55):
            now = index / 10
            current = SensorSnapshot('NORMAL', 1, 0, timestamp=now, impact_at=.3)
            _, final, *_ = scene.update(frame, [second], [points(True)], now, current)
            self.assertNotEqual(final.status, 'FALL_DETECTED')
        self.assertEqual(scene.imu_track, 2)

    def test_impact_while_multiple_people_visible_cannot_be_reused(self):
        scene = SceneAnalyzer(build_parser().parse_args([]))
        frame = np.zeros((240, 320, 3), np.uint8)
        one, other = [20, 20, 150, 150, .9], [170, 20, 310, 150, .9]
        scene.update(frame, [one], [points()], 0, SensorSnapshot('NORMAL', 1, 0, 0))
        scene.update(frame, [one, other], [points(), points()], .1,
                     SensorSnapshot('IMPACT', 1, 200, .1, .1))
        for index in range(2, 37):
            now = index / 10
            sample = SensorSnapshot('NORMAL', 1, 0, timestamp=now, impact_at=.1)
            _, final, *_ = scene.update(frame, [one], [points(True)], now, sample)
            self.assertNotEqual(final.status, 'FALL_DETECTED')
        self.assertEqual(scene.imu_track, 1)


if __name__ == '__main__':
    unittest.main()
