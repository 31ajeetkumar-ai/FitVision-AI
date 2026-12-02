"""
FitVision AI - Basic tests for core logic (deterministic components).
Run with: python -m pytest tests/ -v   (or: python tests/test_rep_counter.py)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.cv.rep_counter import get_counter
from app.cv.feature_extractor import calculate_angle


def test_squat_full_rep_counts_once():
    counter = get_counter("squat")
    sequence = [170, 150, 120, 90, 80, 90, 120, 150, 170]
    for angle in sequence:
        counter.update({"knee_angle": angle})
    assert counter.reps == 1, f"Expected 1 rep, got {counter.reps}"


def test_squat_partial_movement_does_not_count():
    counter = get_counter("squat")
    sequence = [170, 165, 160, 165, 170]  # never reaches descending threshold
    for angle in sequence:
        counter.update({"knee_angle": angle})
    assert counter.reps == 0, f"Expected 0 reps for partial movement, got {counter.reps}"


def test_bicep_curl_three_reps():
    counter = get_counter("bicep_curl")
    single_rep = [170, 150, 120, 90, 60, 40, 60, 90, 120, 150, 170]
    for _ in range(3):
        for angle in single_rep:
            counter.update({"elbow_angle": angle})
    assert counter.reps == 3, f"Expected 3 reps, got {counter.reps}"


def test_pushup_detects_sagging_hips():
    counter = get_counter("pushup")
    single_rep = [170, 150, 130, 110, 95, 80, 95, 110, 130, 150, 170]
    result = None
    for angle in single_rep:
        result = counter.update({"elbow_angle": angle, "body_line_angle": 130})  # sagging
    assert counter.reps == 1
    assert counter.good_form_reps == 0
    assert len(result["flags"]) > 0


def test_calculate_angle_right_angle():
    # a=(0,1), b=(0,0), c=(1,0) -> 90 degree angle at b
    angle = calculate_angle((0, 1, 0, 1), (0, 0, 0, 1), (1, 0, 0, 1))
    assert abs(angle - 90) < 1, f"Expected ~90 degrees, got {angle}"


def test_calculate_angle_straight_line():
    # a=(0,0), b=(1,0), c=(2,0) -> 180 degree (straight)
    angle = calculate_angle((0, 0, 0, 1), (1, 0, 0, 1), (2, 0, 0, 1))
    assert abs(angle - 180) < 1, f"Expected ~180 degrees, got {angle}"


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    passed, failed = 0, 0
    for t in tests:
        try:
            t()
            print(f"PASS: {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {t.__name__} - {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
