from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from app.config import settings


# --- 1. Password Hashing ---

def hash_password(password: str) -> str:
    """Converts a plain-text password into an unreadable bcrypt hash."""
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Checks if the typed password matches the hashed password stored in auth_db."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


# --- 2. JWT Tokens ---

def create_access_token(data: dict) -> str:
    """Creates a signed JWT digital ID card containing user_id, org_id, and role."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    """Verifies the JWT signature and returns its payload, or None if invalid/expired."""
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.PyJWTError:
        return None