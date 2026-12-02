"""
FitVision AI - Workout Session Service

Saves completed workout sessions (and per-exercise results) to the database,
and retrieves history. This is where a "Day 1 -> Day N" history comes from -
every row here is a real saved DB record, not hardcoded data.
"""
from datetime import datetime
from sqlalchemy.orm import joinedload
from app.models.models import WorkoutSession, ExerciseSession, Exercise
from app.database.db import get_session
from app.gamification.gamification_service import award_workout_completion


def start_session_record(user_id: int, workout_plan_id: int | None) -> int:
    """Create a WorkoutSession row at the start of a live workout. Returns session id."""
    session = get_session()
    try:
        ws = WorkoutSession(
            user_id=user_id,
            workout_plan_id=workout_plan_id,
            date=datetime.utcnow(),
            completed=False,
        )
        session.add(ws)
        session.commit()
        session.refresh(ws)
        return ws.id
    finally:
        session.close()


def save_exercise_result(workout_session_id: int, exercise_id: int, reps_completed: int,
                          reps_target: int, good_form_reps: int, avg_confidence: float = 0.0,
                          notes: str = ""):
    session = get_session()
    try:
        es = ExerciseSession(
            workout_session_id=workout_session_id,
            exercise_id=exercise_id,
            reps_completed=reps_completed,
            reps_target=reps_target,
            good_form_reps=good_form_reps,
            avg_confidence=avg_confidence,
            notes=notes,
        )
        session.add(es)
        session.commit()
    finally:
        session.close()


def complete_session(workout_session_id: int, duration_seconds: int, user_id: int) -> dict:
    """
    Mark a workout session complete, compute aggregate reps, award XP/coins/streak,
    and store the summary. Returns the gamification summary for the completion screen.
    """
    session = get_session()
    try:
        ws = session.query(WorkoutSession).filter_by(id=workout_session_id).first()
        if not ws:
            raise ValueError("Workout session not found.")

        ex_sessions = session.query(ExerciseSession).filter_by(workout_session_id=workout_session_id).all()
        total_reps = sum(e.reps_completed for e in ex_sessions)
        good_reps = sum(e.good_form_reps for e in ex_sessions)

        ws.completed = True
        ws.duration_seconds = duration_seconds
        ws.form_feedback_summary = "Good" if total_reps == 0 or good_reps / max(total_reps, 1) >= 0.7 else "Needs Improvement"
        session.commit()
    finally:
        session.close()

    gam_summary = award_workout_completion(user_id, good_form_reps=good_reps, total_reps=total_reps)

    session = get_session()
    try:
        ws = session.query(WorkoutSession).filter_by(id=workout_session_id).first()
        ws.xp_earned = gam_summary["xp_gained"]
        ws.coins_earned = gam_summary["coins_gained"]
        session.commit()
    finally:
        session.close()

    gam_summary["total_reps"] = total_reps
    gam_summary["good_form_reps"] = good_reps
    return gam_summary


def get_history(user_id: int, limit: int = 30):
    session = get_session()
    try:
        return (
            session.query(WorkoutSession)
            .options(joinedload(WorkoutSession.exercise_sessions).joinedload(ExerciseSession.exercise))
            .filter_by(user_id=user_id)
            .order_by(WorkoutSession.date.desc())
            .limit(limit)
            .all()
        )
    finally:
        session.close()


def get_session_detail(workout_session_id: int):
    session = get_session()
    try:
        return (
            session.query(WorkoutSession)
            .options(joinedload(WorkoutSession.exercise_sessions).joinedload(ExerciseSession.exercise))
            .filter_by(id=workout_session_id)
            .first()
        )
    finally:
        session.close()
