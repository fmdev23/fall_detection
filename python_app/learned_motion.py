"""NHUT/MINH keypoint motion classifier for camera warnings."""
from collections import deque
from dataclasses import dataclass
import json
import math
from pathlib import Path

import numpy as np

MODEL_PATH = Path(__file__).with_name("learned_motion.json")
SAMPLE_INTERVAL = .1


def _center(points, indices):
    visible = [points[index][:2] for index in indices
               if points[index] is not None and len(points[index]) >= 3
               and all(math.isfinite(value) for value in points[index][:3])
               and .35 <= points[index][2] <= 1 and any(points[index][:2])]
    return tuple(sum(axis)/len(axis) for axis in zip(*visible)) if visible else None


def _direction(first, second):
    if first is None or second is None:
        return (0., 0., 0.)
    dx, dy = second[0]-first[0], second[1]-first[1]
    length = math.hypot(dx, dy)
    return (abs(dx)/length, dy/length, 1.) if length >= 2 else (0., 0., 0.)


@dataclass(frozen=True)
class PoseSample:
    shoulder: tuple
    hip: tuple
    feet: tuple | None
    height: float
    scale: float
    static: tuple


def _describe(box, points):
    if points is None or len(points) != 17 or len(box) < 4 or not all(map(math.isfinite, box[:4])):
        return None
    shoulder, hip = _center(points, (5, 6)), _center(points, (11, 12))
    if shoulder is None or hip is None or math.dist(shoulder, hip) < 4:
        return None
    knee, ankle = _center(points, (13, 14)), _center(points, (15, 16))
    width, height = max(1., box[2]-box[0]), max(1., box[3]-box[1])
    scale = max(math.dist(shoulder, hip)*2.5, height, width, 12.)
    static = (math.log(width/height), *_direction(shoulder, hip), *_direction(hip, knee),
              *_direction(knee, ankle), *_direction(hip, ankle), *_direction(shoulder, ankle))
    return PoseSample(shoulder, hip, ankle, height, scale, static)


class MotionModel:
    def __init__(self, data):
        motion = data["motion"]
        self.mean = np.asarray(motion["mean"], dtype=float)
        self.scale = np.asarray(motion["scale"], dtype=float)
        self.weights = np.asarray(motion["weights"], dtype=float)
        policy = data["policy"]
        self.threshold = float(policy["motion_threshold"])
        self.immediate = float(policy["motion_confirmation"]["immediate"])
        self.max_gap = float(policy["motion_confirmation"]["max_gap"])
        self.samples_required = int(policy["motion_confirmation"]["frames"])
        if (data["feature_version"] != 1 or self.mean.shape != (34,) or self.scale.shape != (34,)
                or self.weights.shape != (35, 2) or not np.all(self.scale > 0)
                or not all(np.isfinite(array).all() for array in (self.mean, self.scale, self.weights))
                or not 0 <= self.threshold <= self.immediate <= 1
                or not math.isfinite(self.max_gap) or self.max_gap <= 0
                or self.samples_required < 1):
            raise ValueError("Cấu hình learned motion không hợp lệ.")

    @classmethod
    def load(cls, path=MODEL_PATH):
        if not path.is_file():
            return None
        try:
            return cls(json.loads(path.read_text(encoding="utf-8")))
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Không đọc được learned motion từ {path.name}.") from error

    def score(self, features):
        normalized = np.clip((np.asarray(features)-self.mean)/self.scale, -6, 6)
        logits = normalized @ self.weights[:-1] + self.weights[-1]
        values = np.exp(logits - logits.max())
        return float(values[1] / values.sum())


class TrackMotion:
    """Sample at most 10 Hz and evaluate temporal features on one track."""
    def __init__(self):
        self.history = deque()
        self.sampled_at = self.last_candidate = self.last_risk = None
        self.candidate_count = 0
        self.available = False

    def _features(self, box, points, now):
        while self.history and now-self.history[0][0] > .95:
            self.history.popleft()
        pose = _describe(box, points)
        if pose is None:
            return None
        recent = [(at, old) for at, old in self.history if now-at >= .14]
        self.history.append((now, pose))
        if not recent:
            return None
        features = list(pose.static)
        for interval in (.3, .65):
            at, old = min(recent, key=lambda item: abs(now-item[0]-interval))
            features.extend((now-at, (pose.shoulder[1]-old.shoulder[1])/old.scale,
                             (pose.hip[1]-old.hip[1])/old.scale,
                             abs(pose.hip[0]-old.hip[0])/old.scale,
                             math.log(pose.height/old.height), pose.static[1]-old.static[1],
                             pose.static[0]-old.static[0],
                             (pose.feet[1]-old.feet[1])/old.scale if pose.feet and old.feet else 0.,
                             float(bool(pose.feet and old.feet))))
        return features

    def update(self, model, box, points, now):
        active = self.last_risk is not None and now-self.last_risk < 1
        if self.sampled_at is not None and now-self.sampled_at < SAMPLE_INTERVAL - 1e-9:
            return self.available, active, False
        self.sampled_at = now
        features = self._features(box, points, now)
        self.available = features is not None
        score = model.score(features) if self.available else None
        if score is None or score < model.threshold:
            self.last_candidate = None
            self.candidate_count = 0
            return self.available, active, False
        if self.last_candidate is None or now-self.last_candidate > model.max_gap:
            self.candidate_count = 0
        self.candidate_count += 1
        self.last_candidate = now
        risk = score >= model.immediate or self.candidate_count >= model.samples_required
        if risk:
            self.last_risk = now
        return self.available, risk or active, risk and not active
