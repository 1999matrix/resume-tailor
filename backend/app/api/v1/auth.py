from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.exceptions import AppHTTPException
from app.core.rate_limit import rate_limit_auth
from app.core.security import REFRESH_COOKIE
from app.core.config import settings
from app.db.session import get_db
from app.models.entities import User
from app.schemas.auth import LoginRequest, RegisterRequest, RegisterResponse, TokenResponse, UserPublic
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_refresh_cookie(response: Response, plain: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=plain,
        httponly=True,
        samesite="lax",
        path="/api/v1/auth",
        secure=settings.cookie_secure,
        max_age=settings.refresh_token_days * 86400,
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE, path="/api/v1/auth")


@router.post("/register", response_model=RegisterResponse, status_code=201)
def register(body: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if not rate_limit_auth(request):
        raise AppHTTPException(429, "Too many requests", "RATE_LIMITED")
    user = auth_service.register_user(db, body.email, body.password)
    return RegisterResponse(id=user.id, email=user.email)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    if not rate_limit_auth(request):
        raise AppHTTPException(429, "Too many requests", "RATE_LIMITED")
    _user, access, plain, expires_in = auth_service.login_user(db, body.email, body.password)
    _set_refresh_cookie(response, plain)
    return TokenResponse(access_token=access, expires_in=expires_in)


@router.post("/refresh", response_model=TokenResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    plain = request.cookies.get(REFRESH_COOKIE)
    if not plain:
        raise AppHTTPException(401, "Invalid refresh token", "INVALID_REFRESH_TOKEN")
    _user, access, new_plain, expires_in = auth_service.refresh_session(db, plain)
    _set_refresh_cookie(response, new_plain)
    return TokenResponse(access_token=access, expires_in=expires_in)


@router.post("/logout", status_code=204)
def logout(response: Response, request: Request, db: Session = Depends(get_db)):
    plain = request.cookies.get(REFRESH_COOKIE)
    auth_service.logout_user(db, plain)
    _clear_refresh_cookie(response)


@router.get("/me", response_model=UserPublic)
def me(user: User = Depends(get_current_user)):
    return user