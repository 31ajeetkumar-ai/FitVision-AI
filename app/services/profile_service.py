"""
FitVision AI - Profile service.
"""
from app.models.models import Profile
from app.database.db import get_session

VALID_GOALS = ["general_fitness", "strength", "mobility", "consistency", "beginner"]
VALID_LEVELS = ["beginner", "intermediate"]


def create_or_update_profile(user_id: int, age: int, goal: str, experience_level: str,
                              preferred_duration_min: int = 15,
                              workout_frequency_per_week: int = 3) -> Profile:
    if goal not in VALID_GOALS:
        raise ValueError(f"Invalid goal: {goal}")
    if experience_level not in VALID_LEVELS:
        raise ValueError(f"Invalid experience level: {experience_level}")

    session = get_session()
    try:
        profile = session.query(Profile).filter_by(user_id=user_id).first()
        if profile:
            profile.age = age
            profile.goal = goal
            profile.experience_level = experience_level
            profile.preferred_duration_min = preferred_duration_min
            profile.workout_frequency_per_week = workout_frequency_per_week
        else:
            profile = Profile(
                user_id=user_id,
                age=age,
                goal=goal,
                experience_level=experience_level,
                preferred_duration_min=preferred_duration_min,
                workout_frequency_per_week=workout_frequency_per_week,
            )
            session.add(profile)
        session.commit()
        session.refresh(profile)
        return profile
    finally:
        session.close()


def get_profile(user_id: int) -> Profile | None:
    session = get_session()
    try:
        return session.query(Profile).filter_by(user_id=user_id).first()
    finally:
        session.close()
