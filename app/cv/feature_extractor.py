"""
FitVision AI - Feature Extraction

Converts raw MediaPipe landmarks into engineered features (joint angles).
This is DETERMINISTIC geometry, not machine learning - but its output feeds
both the deterministic rep-counter state machine AND the ML form classifier.
"""
import numpy as np


def calculate_angle(a, b, c):
    """
    Calculate the angle (in degrees) at point b, formed by points a-b-c.
    a, b, c are (x, y) tuples (normalized image coordinates).
    """
    a = np.array(a[:2])
    b = np.array(b[:2])
    c = np.array(c[:2])

    ba = a - b
    bc = c - b

    cos_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-8)
    cos_angle = np.clip(cos_angle, -1.0, 1.0)
    angle = np.degrees(np.arccos(cos_angle))
    return float(angle)


def get_best_side(landmarks, joint_names):
    """
    MediaPipe gives both left/right landmarks. Pick whichever side has higher
    average visibility (handles side-facing users more robustly).
    """
    left_vis = np.mean([landmarks[f"left_{j}"][3] for j in joint_names])
    right_vis = np.mean([landmarks[f"right_{j}"][3] for j in joint_names])
    return "left" if left_vis >= right_vis else "right"


def extract_squat_features(landmarks):
    """Returns dict: knee_angle, hip_angle, side used."""
    side = get_best_side(landmarks, ["hip", "knee", "ankle"])
    hip = landmarks[f"{side}_hip"]
    knee = landmarks[f"{side}_knee"]
    ankle = landmarks[f"{side}_ankle"]
    shoulder = landmarks[f"{side}_shoulder"]

    knee_angle = calculate_angle(hip, knee, ankle)
    hip_angle = calculate_angle(shoulder, hip, knee)

    return {"knee_angle": knee_angle, "hip_angle": hip_angle, "side": side}


def extract_bicep_curl_features(landmarks):
    """Returns dict: elbow_angle, side used."""
    side = get_best_side(landmarks, ["shoulder", "elbow", "wrist"])
    shoulder = landmarks[f"{side}_shoulder"]
    elbow = landmarks[f"{side}_elbow"]
    wrist = landmarks[f"{side}_wrist"]

    elbow_angle = calculate_angle(shoulder, elbow, wrist)

    return {"elbow_angle": elbow_angle, "side": side}


def extract_pushup_features(landmarks):
    """Returns dict: elbow_angle, body_line_angle (shoulder-hip-knee), side used."""
    side = get_best_side(landmarks, ["shoulder", "elbow", "wrist"])
    shoulder = landmarks[f"{side}_shoulder"]
    elbow = landmarks[f"{side}_elbow"]
    wrist = landmarks[f"{side}_wrist"]
    hip = landmarks[f"{side}_hip"]
    knee = landmarks[f"{side}_knee"]

    elbow_angle = calculate_angle(shoulder, elbow, wrist)
    body_line_angle = calculate_angle(shoulder, hip, knee)  # should stay near 180 (straight body)

    return {"elbow_angle": elbow_angle, "body_line_angle": body_line_angle, "side": side}


EXTRACTORS = {
    "squat": extract_squat_features,
    "bicep_curl": extract_bicep_curl_features,
    "pushup": extract_pushup_features,
}


def extract_features(exercise_key, landmarks):
    """Dispatch to the right extractor for the given exercise."""
    if exercise_key not in EXTRACTORS:
        raise ValueError(f"Unknown exercise: {exercise_key}")
    return EXTRACTORS[exercise_key](landmarks)
