"""
FitVision AI - Gamification Service

XP, coins, levels, streaks, badges. All computed and persisted for real -
no fake/hardcoded numbers.
"""
from datetime import datetime, timedelta
from app.models.models import Gamification, Achievement
from app.database.db import get_session
from app.config import (
    XP_PER_GOOD_REP, XP_PER_WORKOUT_COMPLETE, COINS_PER_WORKOUT_COMPLETE,
    LEVEL_THRESHOLDS,
)


def _level_for_xp(xp: int):
    level, name = 1, "Starter"
    for lvl, lvl_name, threshold in LEVEL_THRESHOLDS:
        if xp >= threshold:
            level, name = lvl, lvl_name
    return level, name


def get_or_create_gamification(session, user_id: int) -> Gamification:
    gam = session.query(Gamification).filter_by(user_id=user_id).first()
    if not gam:
        gam = Gamification(user_id=user_id, xp=0, coins=0, level=1, current_streak=0, longest_streak=0)
        session.add(gam)
        session.commit()
        session.refresh(gam)
    return gam


def award_workout_completion(user_id: int, good_form_reps: int, total_reps: int) -> dict:
    """
    Called when a workout session finishes. Awards XP/coins, updates streak,
    checks for new badges. Returns a summary dict for the completion screen.
    """
    session = get_session()
    try:
        gam = get_or_create_gamification(session, user_id)

        xp_from_reps = good_form_reps * XP_PER_GOOD_REP
        xp_gained = xp_from_reps + XP_PER_WORKOUT_COMPLETE
        coins_gained = COINS_PER_WORKOUT_COMPLETE

        gam.xp += xp_gained
        gam.coins += coins_gained

        # Streak logic: consecutive calendar days
        today = datetime.utcnow().date()
        if gam.last_workout_date:
            last_date = gam.last_workout_date.date()
            if last_date == today:
                pass  # already worked out today, streak unchanged
            elif last_date == today - timedelta(days=1):
                gam.current_streak += 1
            else:
                gam.current_streak = 1
        else:
            gam.current_streak = 1

        gam.longest_streak = max(gam.longest_streak, gam.current_streak)
        gam.last_workout_date = datetime.utcnow()

        new_level, level_name = _level_for_xp(gam.xp)
        leveled_up = new_level > gam.level
        gam.level = new_level

        session.commit()

        new_badges = _check_badges(session, user_id, gam)

        session.refresh(gam)
        return {
            "xp_gained": xp_gained,
            "coins_gained": coins_gained,
            "total_xp": gam.xp,
            "total_coins": gam.coins,
            "level": gam.level,
            "level_name": level_name,
            "leveled_up": leveled_up,
            "current_streak": gam.current_streak,
            "longest_streak": gam.longest_streak,
            "new_badges": new_badges,
        }
    finally:
        session.close()


def _check_badges(session, user_id: int, gam: Gamification) -> list:
    """Award streak/level badges if newly earned. Returns list of newly-unlocked names."""
    candidates = []
    if gam.current_streak >= 7:
        candidates.append(("Consistency Builder", "Completed workouts 7 days in a row."))
    if gam.current_streak >= 3:
        candidates.append(("On a Roll", "3-day workout streak."))
    if gam.level >= 2:
        candidates.append(("Level Up: Consistent", "Reached Level 2 - Consistent."))

    new_badges = []
    for name, desc in candidates:
        exists = session.query(Achievement).filter_by(user_id=user_id, badge_name=name).first()
        if not exists:
            session.add(Achievement(user_id=user_id, badge_name=name, description=desc))
            new_badges.append(name)
    if new_badges:
        session.commit()
    return new_badges


def get_gamification_summary(user_id: int) -> dict:
    session = get_session()
    try:
        gam = get_or_create_gamification(session, user_id)
        _, level_name = _level_for_xp(gam.xp)
        return {
            "xp": gam.xp,
            "coins": gam.coins,
            "level": gam.level,
            "level_name": level_name,
            "current_streak": gam.current_streak,
            "longest_streak": gam.longest_streak,
        }
    finally:
        session.close()


def get_achievements(user_id: int):
    session = get_session()
    try:
        return session.query(Achievement).filter_by(user_id=user_id).order_by(Achievement.unlocked_at.desc()).all()
    finally:
        session.close()
