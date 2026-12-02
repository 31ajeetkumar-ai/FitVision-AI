"""
FitVision AI - Global configuration
"""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DB_PATH = os.path.join(BASE_DIR, "fitvision.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

MODEL_DIR = os.path.join(BASE_DIR, "models")
FORM_MODEL_PATH = os.path.join(MODEL_DIR, "form_classifier.pkl")

PROCESSED_DATA_DIR = os.path.join(BASE_DIR, "data", "processed")
TRAINING_DATA_PATH = os.path.join(PROCESSED_DATA_DIR, "form_training_data.csv")

# Rep-counting angle thresholds (degrees) - tuned for average adult body proportions.
# These are deterministic geometric thresholds, NOT machine-learned.
EXERCISE_THRESHOLDS = {
    "squat": {
        "standing_angle_min": 160,   # knee angle when standing straight
        "bottom_angle_max": 100,     # knee angle at bottom of squat
        "joint_triplet": ("hip", "knee", "ankle"),
    },
    "bicep_curl": {
        "extended_angle_min": 150,   # elbow angle when arm extended
        "curled_angle_max": 60,      # elbow angle when curled
        "joint_triplet": ("shoulder", "elbow", "wrist"),
    },
    "pushup": {
        "up_angle_min": 155,         # elbow angle at top
        "down_angle_max": 95,        # elbow angle at bottom
        "joint_triplet": ("shoulder", "elbow", "wrist"),
    },
}

# Voice coach cooldown so it doesn't speak every frame
VOICE_COOLDOWN_SECONDS = 3.0

# Gamification constants
XP_PER_GOOD_REP = 5
XP_PER_WORKOUT_COMPLETE = 50
XP_PER_DAILY_GOAL = 25
COINS_PER_WORKOUT_COMPLETE = 30

LEVEL_THRESHOLDS = [
    (1, "Starter", 0),
    (2, "Consistent", 200),
    (3, "Active", 600),
    (4, "Dedicated", 1500),
    (5, "Strong Habit", 3000),
]

SAFETY_DISCLAIMER = (
    "FitVision AI is a fitness coaching tool, not a medical device. "
    "It does not diagnose injuries or medical conditions. Stop immediately if you "
    "feel pain, dizziness, or discomfort, and consult a qualified professional if needed."
)
