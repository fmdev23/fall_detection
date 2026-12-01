from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

import numpy as np

from python_app.learned_motion import MotionModel, TrackMotion
from python_app.main import build_parser
from python_app.scene_analyzer import SceneAnalyzer


BOX = [25, 10, 85, 105, .9]


def keypoints():
    points = [[0, 0, 0] for _ in range(17)]
    for index, point in ((5, [40, 20, .9]), (11, [40, 60, .9]),
                         (13, [40, 80, .9]), (15, [40, 100, .9])):
        points[index] = point
    return points


class LearnedMotionTests(TestCase):
    def test_model_uses_the_original_temporal_feature_size(self):
        model = MotionModel.load()
        track = TrackMotion()
        self.assertEqual(track.update(model, BOX, keypoints(), 0), (False, False, False))
        self.assertTrue(track.update(model, BOX, keypoints(), .2)[0])
        self.assertGreaterEqual(model.score(np.zeros(34)), 0.)
        self.assertLessEqual(model.score(np.zeros(34)), 1.)

    def test_reset_and_confirmation_follow_sample_time(self):
        model = SimpleNamespace(score=Mock(return_value=.72), threshold=.70,
                                immediate=.75, samples_required=2, max_gap=.65)
        track = TrackMotion()
        for now in (0, .1):
            self.assertEqual(track.update(model, BOX, keypoints(), now), (False, False, False))
        self.assertEqual(track.update(model, BOX, keypoints(), .2), (True, False, False))
        self.assertEqual(track.update(model, BOX, keypoints(), .25), (True, False, False))
        model.score.assert_called_once()
        self.assertEqual(track.update(model, BOX, keypoints(), .3), (True, True, True))
        self.assertEqual(track.update(model, BOX, None, 1.5), (False, False, False))

    def test_missing_model_uses_rules_and_corrupt_model_is_reported(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "weights.json"
            self.assertIsNone(MotionModel.load(path))
            path.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "weights.json"):
                MotionModel.load(path)

    def test_learned_warning_does_not_replace_geometric_posture_or_confirm_fall(self):
        scene = SceneAnalyzer(build_parser().parse_args(["--motion-model", "learned"]))
        scene.motion_model.score = Mock(return_value=.99)
        frame = np.zeros((120, 120, 3), np.uint8)
        early = []
        for index in range(18):
            posture, fusion, _, event, _, _ = scene.update(frame, [BOX], [keypoints()], index/10)
            self.assertEqual(posture.status, "UPRIGHT")
            self.assertFalse(fusion.alert)
            early.append(event)
        self.assertEqual(sum(early), 1)
