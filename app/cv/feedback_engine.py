"""
FitVision AI - Feedback Engine

Combines the deterministic rep-counter output (phase, flags) with the ML
form-quality label to produce a single, human-readable feedback message and
a color status ('green' | 'yellow' | 'red') for the live HUD.
"""
import random

GOOD_MESSAGES = [
    "Great form!",
    "Nice rep!",
    "Keep it up, looking solid.",
]

WARNING_MESSAGES = [
    "Slow down your movement.",
    "Try to keep your movement controlled.",
    "Adjust your position slightly.",
]

READY_MESSAGE = "Get into position and start when ready."
COMPLETE_MESSAGE = "Workout complete! Great effort."


def get_feedback(rep_result: dict, ml_form_label: str | None) -> dict:
    """
    rep_result: output of a RepCounter.update() call
      {'phase':..., 'reps':..., 'rep_completed':..., 'flags': [...]}
    ml_form_label: 'good' | 'needs_correction' | None (None if ML unavailable)

    Returns: {'message': str, 'color': 'green'|'yellow'|'red'}
    """
    # Rule-based flags take priority (explicit geometric issue detected)
    if rep_result.get("flags"):
        return {"message": rep_result["flags"][0], "color": "yellow"}

    if rep_result.get("rep_completed"):
        if ml_form_label == "needs_correction":
            return {"message": random.choice(WARNING_MESSAGES), "color": "yellow"}
        return {"message": random.choice(GOOD_MESSAGES), "color": "green"}

    # Mid-movement, no rep completed yet - neutral status showing current phase
    phase = rep_result.get("phase", "")
    return {"message": f"Phase: {phase.capitalize()}", "color": "green"}
