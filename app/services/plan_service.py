"""
FitVision AI - Personalized Workout Planner.

Rule-based plan generation (deterministic, explainable) based on:
- experience level
- goal
- recent consistency (from gamification/progress history)

This is intentionally rule-based rather than ML: workout prescription safety
should be predictable and explainable, not a black box.
"""
from sqlalchemy.orm import joinedload
from app.models.models import WorkoutPlan, WorkoutPlanExercise, Exercise, WorkoutSession
from app.database.db import get_session

# Base reps/sets by experience level, per exercise difficulty
BASE_REPS = {
    "beginner": {"easy": 8, "medium": 6},
    "intermediate": {"easy": 12, "medium": 10},
}


def generate_plan(user_id: int, experience_level: str) -> WorkoutPlan:
    """Create a new active workout plan for the user, using all seeded exercises."""
    session = get_session()
    try:
        # Deactivate old plans
        session.query(WorkoutPlan).filter_by(user_id=user_id, is_active=True).update({"is_active": False})

        difficulty_tier = _compute_difficulty_tier(session, user_id)

        plan = WorkoutPlan(user_id=user_id, is_active=True, difficulty_tier=difficulty_tier)
        session.add(plan)
        session.commit()
        session.refresh(plan)

        exercises = session.query(Exercise).all()
        for ex in exercises:
            base = BASE_REPS.get(experience_level, BASE_REPS["beginner"]).get(ex.difficulty, 8)
            # difficulty_tier bumps reps slightly with consistency (max +40%)
            adjusted_reps = int(base * (1 + 0.1 * min(difficulty_tier - 1, 4)))
            pe = WorkoutPlanExercise(
                workout_plan_id=plan.id,
                exercise_id=ex.id,
                target_sets=1,
                target_reps=adjusted_reps,
            )
            session.add(pe)
        session.commit()
        session.refresh(plan)
        return plan
    finally:
        session.close()


def _compute_difficulty_tier(session, user_id: int) -> int:
    """
    Deterministic progression rule:
    tier increases by 1 for every 5 completed workout sessions, capped at tier 5.
    This directly implements the "gradual, non-aggressive progression" requirement.
    """
    completed = session.query(WorkoutSession).filter_by(user_id=user_id, completed=True).count()
    tier = 1 + completed // 5
    return min(tier, 5)


def get_active_plan(user_id: int) -> WorkoutPlan | None:
    session = get_session()
    try:
        return session.query(WorkoutPlan).filter_by(user_id=user_id, is_active=True).first()
    finally:
        session.close()


def get_plan_exercises(plan_id: int):
    session = get_session()
    try:
        return (
            session.query(WorkoutPlanExercise)
            .options(joinedload(WorkoutPlanExercise.exercise))
            .filter_by(workout_plan_id=plan_id)
            .all()
        )
    finally:
        session.close()


def explain_progression(user_id: int) -> str:
    session = get_session()
    try:
        completed = session.query(WorkoutSession).filter_by(user_id=user_id, completed=True).count()
        tier = _compute_difficulty_tier(session, user_id)
        remaining = 5 - (completed % 5)
        if tier >= 5:
            return "You're at the highest difficulty tier - keep up the consistency!"
        return (
            f"Based on your {completed} completed workouts, you're at difficulty tier {tier}. "
            f"Complete {remaining} more workout(s) to reach the next tier."
        )
    finally:
        session.close()
