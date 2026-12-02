"""
FitVision AI - Exercise Library seed data.

Scope note: reduced to 3 exercises (Squat, Bicep Curl, Push-up) for the
rapid-build MVP so each one gets reliable pose-based detection instead of
spreading effort thin across 5.
"""

EXERCISES = [
    {
        "name": "Squat",
        "instructions": (
            "Stand with feet shoulder-width apart. Lower your hips back and down "
            "as if sitting into a chair, keeping your chest up. Push through your "
            "heels to return to standing."
        ),
        "target_movement": "Hip-knee-ankle flexion and extension (lower body).",
        "common_mistakes": "Knees caving inward, heels lifting, leaning too far forward.",
        "difficulty": "easy",
        "recommended_reps": 12,
        "rest_seconds": 30,
        "safety_notes": "Keep knees aligned with toes. Stop if you feel knee or lower back pain.",
    },
    {
        "name": "Bicep Curl",
        "instructions": (
            "Stand tall, elbows close to your torso. Curl your hands up toward your "
            "shoulders, squeeze, then lower slowly back to the start."
        ),
        "target_movement": "Elbow flexion and extension (upper arm).",
        "common_mistakes": "Swinging the body, using shoulder momentum instead of the arm.",
        "difficulty": "easy",
        "recommended_reps": 12,
        "rest_seconds": 20,
        "safety_notes": "Move in a controlled manner. Stop if you feel elbow or wrist strain.",
    },
    {
        "name": "Push-up",
        "instructions": (
            "Start in a plank position, hands under shoulders. Lower your chest toward "
            "the floor by bending your elbows, then push back up to full extension."
        ),
        "target_movement": "Elbow and shoulder flexion/extension (upper body, core stability).",
        "common_mistakes": "Sagging hips, flaring elbows too wide, partial range of motion.",
        "difficulty": "medium",
        "recommended_reps": 10,
        "rest_seconds": 30,
        "safety_notes": "Keep your core engaged. Stop if you feel wrist or shoulder pain; try knee push-ups as a regression.",
    },
]


def seed_exercises(session):
    """Insert exercise library rows if they don't already exist."""
    from app.models.models import Exercise

    for ex in EXERCISES:
        exists = session.query(Exercise).filter_by(name=ex["name"]).first()
        if not exists:
            session.add(Exercise(**ex))
    session.commit()
