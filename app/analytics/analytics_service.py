"""
FitVision AI - Analytics Service

All numbers here are computed from real database rows - nothing hardcoded.
"""
from datetime import datetime, timedelta
import pandas as pd
from app.models.models import WorkoutSession, ExerciseSession
from app.database.db import get_session
from app.gamification.gamification_service import get_gamification_summary


def get_dashboard_summary(user_id: int) -> dict:
    session = get_session()
    try:
        sessions = session.query(WorkoutSession).filter_by(user_id=user_id, completed=True).all()
        total_workouts = len(sessions)
        total_reps = 0
        for ws in sessions:
            ex_sessions = session.query(ExerciseSession).filter_by(workout_session_id=ws.id).all()
            total_reps += sum(e.reps_completed for e in ex_sessions)

        # Completion rate: completed vs all sessions (including abandoned)
        all_sessions = session.query(WorkoutSession).filter_by(user_id=user_id).count()
        completion_rate = round((total_workouts / all_sessions) * 100, 1) if all_sessions else 0.0
    finally:
        session.close()

    gam = get_gamification_summary(user_id)

    return {
        "total_workouts": total_workouts,
        "total_reps": total_reps,
        "completion_rate": completion_rate,
        **gam,
    }


def get_weekly_activity(user_id: int, weeks_back: int = 8) -> pd.DataFrame:
    """Returns a DataFrame: week_start, workout_count - for a bar chart."""
    session = get_session()
    try:
        cutoff = datetime.utcnow() - timedelta(weeks=weeks_back)
        sessions = (
            session.query(WorkoutSession)
            .filter(WorkoutSession.user_id == user_id, WorkoutSession.completed == True,
                    WorkoutSession.date >= cutoff)
            .all()
        )
    finally:
        session.close()

    if not sessions:
        return pd.DataFrame(columns=["week_start", "workout_count"])

    df = pd.DataFrame([{"date": s.date} for s in sessions])
    df["week_start"] = df["date"].dt.to_period("W").apply(lambda p: p.start_time.date())
    weekly = df.groupby("week_start").size().reset_index(name="workout_count")
    return weekly


def get_reps_over_time(user_id: int, limit: int = 30) -> pd.DataFrame:
    """Returns a DataFrame: date, total_reps - for a line chart, most recent `limit` sessions."""
    session = get_session()
    try:
        sessions = (
            session.query(WorkoutSession)
            .filter_by(user_id=user_id, completed=True)
            .order_by(WorkoutSession.date.desc())
            .limit(limit)
            .all()
        )
        rows = []
        for ws in sessions:
            ex_sessions = session.query(ExerciseSession).filter_by(workout_session_id=ws.id).all()
            reps = sum(e.reps_completed for e in ex_sessions)
            rows.append({"date": ws.date.date(), "total_reps": reps})
    finally:
        session.close()

    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["date", "total_reps"])
    return df.sort_values("date")


def get_duration_trend(user_id: int, limit: int = 30) -> pd.DataFrame:
    session = get_session()
    try:
        sessions = (
            session.query(WorkoutSession)
            .filter_by(user_id=user_id, completed=True)
            .order_by(WorkoutSession.date.desc())
            .limit(limit)
            .all()
        )
        rows = [{"date": s.date.date(), "duration_min": round(s.duration_seconds / 60, 1)} for s in sessions]
    finally:
        session.close()

    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["date", "duration_min"])
    return df.sort_values("date")
