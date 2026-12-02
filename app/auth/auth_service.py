"""
FitVision AI - Authentication service.

Real bcrypt password hashing via passlib. No plaintext passwords stored.
"""
import bcrypt
from app.models.models import User
from app.database.db import get_session


class AuthError(Exception):
    pass


def hash_password(password: str) -> str:
    """Hash a password with bcrypt. Returns a str suitable for DB storage."""
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def register_user(username: str, email: str, password: str) -> User:
    """Create a new user. Raises AuthError on validation failure."""
    if not username or not email or not password:
        raise AuthError("All fields are required.")
    if len(password) < 6:
        raise AuthError("Password must be at least 6 characters.")

    session = get_session()
    try:
        existing = session.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()
        if existing:
            raise AuthError("Username or email already registered.")

        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        session.add(user)
        session.commit()
        session.refresh(user)

        # Initialize gamification row for the new user
        from app.models.models import Gamification
        gam = Gamification(user_id=user.id, xp=0, coins=0, level=1, current_streak=0, longest_streak=0)
        session.add(gam)
        session.commit()

        return user
    finally:
        session.close()


def login_user(username: str, password: str) -> User:
    """Validate credentials and return the User. Raises AuthError on failure."""
    session = get_session()
    try:
        user = session.query(User).filter(User.username == username).first()
        if not user or not verify_password(password, user.password_hash):
            raise AuthError("Invalid username or password.")
        return user
    finally:
        session.close()
