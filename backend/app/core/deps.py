import uuid

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AppHTTPException
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.entities import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not creds or creds.scheme.lower() != "bearer":
        raise AppHTTPException(401, "Missing or invalid authorization", "UNAUTHORIZED")
    try:
        user_id = decode_access_token(creds.credentials)
    except jwt.PyJWTError:
        raise AppHTTPException(401, "Invalid access token", "UNAUTHORIZED")
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise AppHTTPException(401, "User not found or inactive", "UNAUTHORIZED")
    return user