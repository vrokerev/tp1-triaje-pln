import re
import secrets
import time
from collections import OrderedDict, deque
from datetime import UTC, datetime, timedelta
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.audit import record_audit
from app.auth.models import AuthSession
from app.auth.roles import DESTINATIONS, ROLES
from app.auth.security import DUMMY_HASH, token_digest, verify_password
from app.models import User

COOKIE = "tp1_session"
router = APIRouter(prefix="/api/v1", tags=["HU-03"])


class LoginInput(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)
    email: str = Field(min_length=1, max_length=320)
    password: SecretStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValueError("Ingrese un correo electrónico válido")
        return normalized

    @field_validator("password")
    @classmethod
    def valid_password(cls, value: SecretStr) -> SecretStr:
        if not 1 <= len(value.get_secret_value()) <= 1024:
            raise ValueError("La contraseña es obligatoria y admite hasta 1024 caracteres")
        return value


class LoginLimiter:
    """Límite local por proceso/IP; no sustituye protección distribuida al desplegar."""

    def __init__(self):
        self.entries = OrderedDict()
        self.lock = Lock()

    def check(self, client: str):
        with self.lock:
            now = time.monotonic()
            if client not in self.entries and len(self.entries) >= 1024:
                self.entries.popitem(last=False)
            attempts = self.entries.setdefault(client, deque())
            while attempts and now - attempts[0] >= 60:
                attempts.popleft()
            if len(attempts) >= 30:
                raise HTTPException(
                    429, "Demasiados intentos. Espere un minuto.", headers={"Retry-After": "60"}
                )
            attempts.append(now)


def db_session(request: Request):
    with Session(request.app.state.engine) as session:
        yield session


def check_origin(request: Request):
    # Los navegadores no permiten falsificar Origin. No se aceptan POST sin origen.
    if request.headers.get("origin") not in request.app.state.settings.cors_origins:
        raise HTTPException(403, "Origen de solicitud no autorizado")


def identity(user: User):
    return {
        "id": str(user.id),
        "email": user.email,
        "role": user.role,
        "role_label": ROLES[user.role],
        "destination": DESTINATIONS[user.role],
        "is_demo": user.is_demo,
    }


def current_user(request: Request, session: Session = Depends(db_session)):
    token = request.cookies.get(COOKIE)
    if not token or len(token) > 128:
        raise HTTPException(401, "Inicie sesión para continuar")
    row = session.execute(
        select(User, AuthSession)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            AuthSession.token_hash == token_digest(token),
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > datetime.now(UTC),
            User.is_active.is_(True),
        )
    ).first()
    if row is None or row[0].role not in ROLES:
        raise HTTPException(401, "Inicie sesión para continuar")
    return row[0]


@router.post("/auth/login", dependencies=[Depends(check_origin)])
def login(
    data: LoginInput, request: Request, response: Response, session: Session = Depends(db_session)
):
    request.app.state.login_limiter.check(request.client.host if request.client else "unknown")
    user = session.scalar(select(User).where(User.email == data.email))
    verified = verify_password(
        user.password_hash if user else DUMMY_HASH, data.password.get_secret_value()
    )
    if user is None or not verified or not user.is_active or user.role not in ROLES:
        record_audit(session, action="AUTH_LOGIN_FAILED", entity_type="auth", user_id=user.id if user else None, details={"result": "REJECTED"})
        session.commit()
        raise HTTPException(401, "Correo o contraseña incorrectos")
    now = datetime.now(UTC)
    old_token = request.cookies.get(COOKIE)
    if old_token and len(old_token) <= 128:
        session.execute(
            update(AuthSession)
            .where(
                AuthSession.token_hash == token_digest(old_token), AuthSession.revoked_at.is_(None)
            )
            .values(revoked_at=now)
        )
    token = secrets.token_urlsafe(32)
    ttl = request.app.state.settings.session_ttl_minutes
    session.add(
        AuthSession(
            user_id=user.id, token_hash=token_digest(token), expires_at=now + timedelta(minutes=ttl)
        )
    )
    record_audit(session, action="AUTH_LOGIN_SUCCEEDED", entity_type="auth", user_id=user.id, details={"result": "ACCEPTED"})
    session.commit()
    response.set_cookie(
        COOKIE,
        token,
        max_age=ttl * 60,
        httponly=True,
        secure=request.app.state.settings.session_cookie_secure,
        samesite=request.app.state.settings.session_cookie_samesite,
        path="/api/v1",
    )
    return identity(user)


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return identity(user)


@router.post("/auth/logout", status_code=204, dependencies=[Depends(check_origin)])
def logout(request: Request, response: Response, session: Session = Depends(db_session)):
    token = request.cookies.get(COOKIE)
    if token and len(token) <= 128:
        session.execute(
            update(AuthSession)
            .where(AuthSession.token_hash == token_digest(token), AuthSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )
        session.commit()
    response.delete_cookie(
        COOKIE,
        path="/api/v1",
        httponly=True,
        secure=request.app.state.settings.session_cookie_secure,
        samesite=request.app.state.settings.session_cookie_samesite,
    )


@router.get("/access/{role}")
def role_access(role: str, user: User = Depends(current_user)):
    if role not in ROLES or role != user.role:
        raise HTTPException(403, "No tiene permiso para acceder a esta área")
    return {"user": identity(user), "message": "Acceso autorizado", "scope": "HU-03"}
