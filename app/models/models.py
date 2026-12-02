"""
FitVision AI - Database Models (SQLAlchemy ORM)
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(256), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    profile = relationship("Profile", back_populates="user", uselist=False)
    gamification = relationship("Gamification", back_populates="user", uselist=False)
    workout_sessions = relationship("WorkoutSession", back_populates="user")
    workout_plans = relationship("WorkoutPlan", back_populates="user")
    achievements = relationship("Achievement", back_populates="user")
    progress_entries = relationship("Progress", back_populates="user")


class Profile(Base):
    __tablename__ = "profiles"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    age = Column(Integer)
    goal = Column(String(32))                 # general_fitness | strength | mobility | consistency | beginner
    experience_level = Column(String(16))      # beginner | intermediate
    preferred_duration_min = Column(Integer, default=15)
    workout_frequency_per_week = Column(Integer, default=3)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="profile")


class Exercise(Base):
    __tablename__ = "exercises"

    id = Column(Integer, primary_key=True)
    name = Column(String(64), unique=True, nullable=False)
    instructions = Column(Text)
    target_movement = Column(Text)
    common_mistakes = Column(Text)
    difficulty = Column(String(16))            # easy | medium | hard
    recommended_reps = Column(Integer, default=10)
    rest_seconds = Column(Integer, default=30)
    safety_notes = Column(Text)


class WorkoutPlan(Base):
    __tablename__ = "workout_plans"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    difficulty_tier = Column(Integer, default=1)

    user = relationship("User", back_populates="workout_plans")
    plan_exercises = relationship("WorkoutPlanExercise", back_populates="plan")


class WorkoutPlanExercise(Base):
    __tablename__ = "workout_plan_exercises"

    id = Column(Integer, primary_key=True)
    workout_plan_id = Column(Integer, ForeignKey("workout_plans.id"), nullable=False)
    exercise_id = Column(Integer, ForeignKey("exercises.id"), nullable=False)
    target_sets = Column(Integer, default=1)
    target_reps = Column(Integer, default=10)

    plan = relationship("WorkoutPlan", back_populates="plan_exercises")
    exercise = relationship("Exercise")


class WorkoutSession(Base):
    __tablename__ = "workout_sessions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    workout_plan_id = Column(Integer, ForeignKey("workout_plans.id"), nullable=True)
    date = Column(DateTime, default=datetime.utcnow)
    duration_seconds = Column(Integer, default=0)
    xp_earned = Column(Integer, default=0)
    coins_earned = Column(Integer, default=0)
    form_feedback_summary = Column(String(32), default="")
    completed = Column(Boolean, default=False)

    user = relationship("User", back_populates="workout_sessions")
    exercise_sessions = relationship("ExerciseSession", back_populates="workout_session")


class ExerciseSession(Base):
    __tablename__ = "exercise_sessions"

    id = Column(Integer, primary_key=True)
    workout_session_id = Column(Integer, ForeignKey("workout_sessions.id"), nullable=False)
    exercise_id = Column(Integer, ForeignKey("exercises.id"), nullable=False)
    reps_completed = Column(Integer, default=0)
    reps_target = Column(Integer, default=0)
    good_form_reps = Column(Integer, default=0)
    avg_confidence = Column(Float, default=0.0)
    notes = Column(Text)

    workout_session = relationship("WorkoutSession", back_populates="exercise_sessions")
    exercise = relationship("Exercise")


class Progress(Base):
    __tablename__ = "progress"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(DateTime, default=datetime.utcnow)
    total_reps = Column(Integer, default=0)
    total_workouts = Column(Integer, default=0)
    current_streak = Column(Integer, default=0)
    longest_streak = Column(Integer, default=0)

    user = relationship("User", back_populates="progress_entries")


class Gamification(Base):
    __tablename__ = "gamification"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    xp = Column(Integer, default=0)
    coins = Column(Integer, default=0)
    level = Column(Integer, default=1)
    current_streak = Column(Integer, default=0)
    longest_streak = Column(Integer, default=0)
    last_workout_date = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="gamification")


class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    badge_name = Column(String(64))
    description = Column(String(256))
    unlocked_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="achievements")
