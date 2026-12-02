"""
FitVision AI - Rep Counter

DETERMINISTIC state machines. This is intentionally NOT machine learning -
rep counting must be 100% predictable for a live demo. A rep is only counted
after a FULL phase cycle (e.g. standing -> descending -> bottom -> rising ->
standing), never incremented per-frame.

Each counter also flags simple, geometrically-grounded form deviations
(e.g. incomplete range of motion, moving too fast) - these are rule-based,
separate from the ML form-quality classifier in app/ml/.
"""
import time
from app.config import EXERCISE_THRESHOLDS


class RepCounterBase:
    def __init__(self, exercise_key):
        self.exercise_key = exercise_key
        self.reps = 0
        self.good_form_reps = 0
        self.phase = "start"
        self.last_transition_time = time.time()
        self.last_rep_flags = []
        # Per-rep tracking used to build ML features (range of motion, duration, smoothness)
        self._rep_start_time = time.time()
        self._angle_history_this_rep = []

    def reset(self):
        self.__init__(self.exercise_key)

    def _track_angle(self, angle):
        self._angle_history_this_rep.append(angle)

    def _compute_rep_ml_features(self, primary_angle_key="angle"):
        """Compute generic per-rep features for the ML form classifier."""
        hist = self._angle_history_this_rep
        duration = time.time() - self._rep_start_time
        if len(hist) < 2:
            return {"rom": 0.0, "min_angle": 0.0, "duration": duration, "smoothness": 0.0}

        rom = max(hist) - min(hist)
        diffs = [abs(hist[i + 1] - hist[i]) for i in range(len(hist) - 1)]
        smoothness = float(sum(diffs) / len(diffs)) if diffs else 0.0  # avg frame-to-frame jump; lower = smoother
        return {
            "rom": float(rom),
            "min_angle": float(min(hist)),
            "duration": float(duration),
            "smoothness": smoothness,
        }

    def _start_new_rep_tracking(self):
        self._rep_start_time = time.time()
        self._angle_history_this_rep = []


class SquatCounter(RepCounterBase):
    """
    Phases: standing -> descending -> bottom -> rising -> standing (rep++)
    Driven by knee angle. Thresholds from config.EXERCISE_THRESHOLDS['squat'].
    """

    def __init__(self):
        super().__init__("squat")
        self.phase = "standing"
        self._min_knee_angle_this_rep = 180

    def update(self, features):
        thresh = EXERCISE_THRESHOLDS["squat"]
        knee_angle = features["knee_angle"]
        now = time.time()
        rep_completed = False
        flags = []
        ml_features = None
        if self.phase != "standing":
            self._track_angle(knee_angle)

        if self.phase == "standing":
            if knee_angle < thresh["standing_angle_min"] - 10:
                self.phase = "descending"
                self._min_knee_angle_this_rep = knee_angle
                self.last_transition_time = now

        elif self.phase == "descending":
            self._min_knee_angle_this_rep = min(self._min_knee_angle_this_rep, knee_angle)
            if knee_angle <= thresh["bottom_angle_max"]:
                self.phase = "bottom"
                self.last_transition_time = now

        elif self.phase == "bottom":
            if knee_angle > thresh["bottom_angle_max"] + 5:
                self.phase = "rising"
                self.last_transition_time = now

        elif self.phase == "rising":
            if knee_angle >= thresh["standing_angle_min"]:
                self.phase = "standing"
                self.reps += 1
                rep_completed = True

                # Rule-based form check: did the user reach sufficient depth?
                if self._min_knee_angle_this_rep > thresh["bottom_angle_max"] + 15:
                    flags.append("Try to squat a little deeper for a full rep.")
                else:
                    self.good_form_reps += 1

                self._min_knee_angle_this_rep = 180
                self.last_transition_time = now
                ml_features = self._compute_rep_ml_features()
                self._start_new_rep_tracking()

        self.last_rep_flags = flags
        return {
            "phase": self.phase,
            "reps": self.reps,
            "rep_completed": rep_completed,
            "flags": flags,
            "ml_features": ml_features,
        }


class BicepCurlCounter(RepCounterBase):
    """Phases: extended -> curling -> curled -> lowering -> extended (rep++)"""

    def __init__(self):
        super().__init__("bicep_curl")
        self.phase = "extended"
        self._max_angle_this_rep = 0

    def update(self, features):
        thresh = EXERCISE_THRESHOLDS["bicep_curl"]
        elbow_angle = features["elbow_angle"]
        rep_completed = False
        flags = []
        ml_features = None
        if self.phase != "extended":
            self._track_angle(elbow_angle)

        if self.phase == "extended":
            if elbow_angle < thresh["extended_angle_min"] - 15:
                self.phase = "curling"

        elif self.phase == "curling":
            if elbow_angle <= thresh["curled_angle_max"]:
                self.phase = "curled"

        elif self.phase == "curled":
            if elbow_angle > thresh["curled_angle_max"] + 10:
                self.phase = "lowering"

        elif self.phase == "lowering":
            if elbow_angle >= thresh["extended_angle_min"]:
                self.phase = "extended"
                self.reps += 1
                rep_completed = True
                self.good_form_reps += 1  # simple heuristic; full range achieved to get here
                ml_features = self._compute_rep_ml_features()
                self._start_new_rep_tracking()

        self.last_rep_flags = flags
        return {
            "phase": self.phase,
            "reps": self.reps,
            "rep_completed": rep_completed,
            "flags": flags,
            "ml_features": ml_features,
        }


class PushupCounter(RepCounterBase):
    """Phases: up -> descending -> down -> rising -> up (rep++)"""

    def __init__(self):
        super().__init__("pushup")
        self.phase = "up"
        self._min_angle_this_rep = 180

    def update(self, features):
        thresh = EXERCISE_THRESHOLDS["pushup"]
        elbow_angle = features["elbow_angle"]
        body_line_angle = features.get("body_line_angle", 180)
        rep_completed = False
        flags = []
        ml_features = None
        if self.phase != "up":
            self._track_angle(elbow_angle)

        if self.phase == "up":
            if elbow_angle < thresh["up_angle_min"] - 10:
                self.phase = "descending"
                self._min_angle_this_rep = elbow_angle

        elif self.phase == "descending":
            self._min_angle_this_rep = min(self._min_angle_this_rep, elbow_angle)
            if elbow_angle <= thresh["down_angle_max"]:
                self.phase = "down"

        elif self.phase == "down":
            if elbow_angle > thresh["down_angle_max"] + 5:
                self.phase = "rising"

        elif self.phase == "rising":
            if elbow_angle >= thresh["up_angle_min"]:
                self.phase = "up"
                self.reps += 1
                rep_completed = True

                if body_line_angle < 150:
                    flags.append("Keep your hips in line with your shoulders - avoid sagging.")
                else:
                    self.good_form_reps += 1

                self._min_angle_this_rep = 180
                ml_features = self._compute_rep_ml_features()
                self._start_new_rep_tracking()

        self.last_rep_flags = flags
        return {
            "phase": self.phase,
            "reps": self.reps,
            "rep_completed": rep_completed,
            "flags": flags,
            "ml_features": ml_features,
        }


COUNTERS = {
    "squat": SquatCounter,
    "bicep_curl": BicepCurlCounter,
    "pushup": PushupCounter,
}


def get_counter(exercise_key):
    if exercise_key not in COUNTERS:
        raise ValueError(f"Unknown exercise: {exercise_key}")
    return COUNTERS[exercise_key]()
