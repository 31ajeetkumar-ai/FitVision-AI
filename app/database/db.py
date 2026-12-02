"""
FitVision AI - Database engine and session management
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import DATABASE_URL
from app.models.models import Base

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_session():
    """Return a new SQLAlchemy session."""
    return SessionLocal()


def create_all_tables():
    """Create all tables defined in models.py if they don't already exist."""
    Base.metadata.create_all(bind=engine)
