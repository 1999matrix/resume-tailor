import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppHTTPException
from app.core.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token_plain,
    verify_password,
)
from app.models.entities import RefreshToken, User, UserProfile


def register_user(db: Session, email: str, password: str) -> User:
    normalized = email.strip().lower()
    existing = db.query(User).filter(User.email == normalized).first()
    if existing:
        raise AppHTTPException(400, "Email already registered", "EMAIL_EXISTS")
    user = User(email=normalized, password_hash=hash_password(password))
    db.add(user)
    db.flush()
    local_part = normalized.split("@")[0] or "User"
    profile = UserProfile(user_id=user.id, full_name=local_part)
    db.add(profile)
    db.commit()
    db.refresh(user)
    return user


def login_user(db: Session, email: str, password: str) -> tuple[User, str, str, int]:
    normalized = email.strip().lower()
    user = db.query(User).filter(User.email == normalized).first()
    if not user or not verify_password(password, user.password_hash) or not user.is_active:
        raise AppHTTPException(401, "Invalid email or password", "INVALID_CREDENTIALS")
    access, expires_in = create_access_token(user.id)
    plain_refresh = new_refresh_token_plain()
    _store_refresh(db, user.id, plain_refresh)
    db.commit()
    return user, access, plain_refresh, expires_in


def _store_refresh(db: Session, user_id: uuid.UUID, plain: str) -> None:
    expires = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days)
    row = RefreshToken(user_id=user_id, token_hash=hash_refresh_token(plain), expires_at=expires)
    db.add(row)


def refresh_session(db: Session, plain_refresh: str) -> tuple[User, str, str, int]:
    token_hash = hash_refresh_token(plain_refresh)
    row = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
    if not row or row.revoked_at is not None:
        raise AppHTTPException(401, "Invalid refresh token", "INVALID_REFRESH_TOKEN")
    if row.expires_at < datetime.now(timezone.utc):
        raise AppHTTPException(401, "Invalid refresh token", "INVALID_REFRESH_TOKEN")
    user = db.get(User, row.user_id)
    if not user or not user.is_active:
        raise AppHTTPException(401, "Invalid refresh token", "INVALID_REFRESH_TOKEN")
    row.revoked_at = datetime.now(timezone.utc)
    access, expires_in = create_access_token(user.id)
    new_plain = new_refresh_token_plain()
    _store_refresh(db, user.id, new_plain)
    db.commit()
    return user, access, new_plain, expires_in


def logout_user(db: Session, plain_refresh: str | None) -> None:
    if plain_refresh:
        token_hash = hash_refresh_token(plain_refresh)
        row = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
        if row and row.revoked_at is None:
            row.revoked_at = datetime.now(timezone.utc)
            db.commit()