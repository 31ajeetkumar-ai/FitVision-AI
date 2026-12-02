"""
FitVision AI - Initialize database: create tables + seed exercise library.

Run standalone with: python -m app.database.init_db
"""
from app.database.db import create_all_tables, get_session
from app.workouts.exercise_library import seed_exercises


def init():
    create_all_tables()
    session = get_session()
    try:
        seed_exercises(session)
        print("Database initialized and exercises seeded.")
    finally:
        session.close()


if __name__ == "__main__":
    init()
