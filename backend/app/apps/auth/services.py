"""Domain services for authentication and token issuance."""
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import uuid4

import bcrypt
from fastapi import HTTPException, status
import jwt
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import get_settings
from . import repository
from .models import RefreshToken, User
from .schemas import TokenPair, UserCreate

_settings = get_settings()
ALGORITHM = "HS256"


class TokenPayload(BaseModel):
    sub: str
    exp: int


def _hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def _verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


async def register_user(session: AsyncSession, payload: UserCreate) -> User:
    if await repository.get_user_by_email(session, payload.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    if await repository.get_user_by_username(session, payload.username):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already taken")

    user = User(
        email=payload.email,
        username=payload.username,
        password_hash=_hash_password(payload.password),
    )
    return await repository.insert_user(session, user)


def _create_access_token(*, subject: str, expires_delta: timedelta) -> str:
    expire = datetime.now(timezone.utc) + expires_delta
    payload = {"sub": subject, "exp": int(expire.timestamp())}
    return jwt.encode(payload, _settings.secret_key, algorithm=ALGORITHM)


async def create_token_pair(session: AsyncSession, user: User) -> TokenPair:
    access_expires = timedelta(seconds=_settings.access_token_expires_in)
    refresh_expires = timedelta(seconds=_settings.refresh_token_expires_in)
    access_token = _create_access_token(subject=str(user.id), expires_delta=access_expires)

    refresh_token_value = uuid4().hex
    refresh = RefreshToken(
        token=refresh_token_value,
        expires_at=datetime.now(timezone.utc) + refresh_expires,
        user_id=user.id,
    )
    await repository.create_refresh_token(session, refresh)

    return TokenPair(
        access_token=access_token,
        refresh_token=refresh_token_value,
        expires_in=_settings.access_token_expires_in,
    )


async def authenticate(session: AsyncSession, email: str, password: str) -> User:
    user = await repository.get_user_by_email(session, email)
    if not user or not _verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")
    return user


async def rotate_refresh_token(session: AsyncSession, token_value: str) -> TokenPair:
    stored = await repository.find_refresh_token(session, token_value)
    if not stored or stored.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    if stored.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired")
    stored.revoked_at = datetime.now(timezone.utc)

    user = stored.user
    return await create_token_pair(session, user)


def decode_token(token: str) -> TokenPayload:
    try:
        payload = jwt.decode(token, _settings.secret_key, algorithms=[ALGORITHM])
        return TokenPayload.model_validate(payload)
    except jwt.PyJWTError as exc:  # pragma: no cover - encoded errors dynamically sized
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc
