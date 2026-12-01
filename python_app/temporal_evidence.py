"""Track-local timing for one observed transition into a lying posture."""
import math

EPSILON = 1e-9
CONNECTED = ("NORMAL", "IMPACT")


class TransitionEvidence:
    def __init__(self, pre_context, settle_limit, gap, stable_pose):
        self.pre_context = pre_context
        self.settle_limit = settle_limit
        self.gap = gap
        self.stable_pose = stable_pose
        self.last_time = self.previous = None
        self.upright_since = self.upright_at = None
        self.used_edge = self.sensor_floor = None
        self._reset_episode()

    def _reset_episode(self):
        self.onset = self.prior_pose_at = self.last_lying = self.edge = None

    def observe(self, posture, now):
        if self.last_time is not None and now - self.last_time > self.gap + EPSILON:
            self._reset_episode()
            self.upright_since = self.upright_at = self.previous = None
            self.sensor_floor = now
        self.last_time = now

        if posture == "UPRIGHT":
            self._reset_episode()
            if self.previous != "UPRIGHT":
                self.upright_since = now
            if now - self.upright_since + EPSILON >= self.stable_pose:
                self.upright_at = now
        elif posture == "LYING":
            if self.last_lying is not None and now - self.last_lying > self.gap + EPSILON:
                self._reset_episode()
            if self.onset is None:
                self.onset = now
                if self.upright_at is not None and now - self.upright_at <= self.pre_context + EPSILON:
                    self.prior_pose_at = self.upright_at
            elif now > self.last_lying:
                # A lone unpaired LYING observation does not spend prior pose evidence.
                self.upright_at = None
            self.last_lying = now
        elif self.last_lying is not None and now - self.last_lying > self.gap + EPSILON:
            self._reset_episode()

        self.previous = posture

    def match(self, posture, sensor_status, now, impact_at, impact_window):
        if sensor_status not in CONNECTED:
            self.edge = None
            self.sensor_floor = now
            return None
        if (impact_at is None or not math.isfinite(impact_at) or impact_at > now
                or (self.sensor_floor is not None and impact_at < self.sensor_floor)):
            self.edge = None
            return None
        if self.edge is not None:
            if now - self.edge <= impact_window + EPSILON and impact_at >= self.edge:
                return self.edge
            self.edge = None
        if (posture != "LYING" or self.prior_pose_at is None
                or now - impact_at > impact_window + EPSILON
                or (self.used_edge is not None and impact_at <= self.used_edge)):
            return None
        earliest = max(self.onset - self.pre_context, self.prior_pose_at - self.gap)
        if earliest - EPSILON <= impact_at <= self.onset + self.settle_limit + EPSILON:
            # Even an interrupted confirmation consumes this edge for the track.
            self.edge = self.used_edge = impact_at
            self.upright_at = None
        return self.edge
