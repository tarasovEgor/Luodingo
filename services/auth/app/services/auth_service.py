"""
app/services/auth_service.py

Business logic for identity: registration, login, logout, and refresh.
Routers call into this layer; this layer calls models and token_service.
Functions here take plain primitives (not schema objects) so they stay
reusable outside of any one HTTP route.
"""

import bcrypt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.config import settings
from app.models.user import User
from app.schemas.auth import TokenResponse
from app.services import token_service
from app.services.token_service import TokenError


REFRESH_TOKEN_MINUTES = 60 * 24 * 30  # 30 days


async def register_user(email: str, password: str, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.email == email.lower()))
    if result.scalar_one_or_none():
        raise ValueError("Email already registered")

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user = User(email=email.lower(), hashed_password=hashed)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def login_user(email: str, password: str, db: AsyncSession, redis: Redis) -> TokenResponse:
    result = await db.execute(select(User).where(User.email == email.lower()))
    user = result.scalar_one_or_none()

    if not user or not bcrypt.checkpw(password.encode(), user.hashed_password.encode()):
        raise ValueError("Invalid credentials")

    access_token, _, _ = token_service.create_token(
        {"sub": str(user.id)}, minutes=settings.jwt_expire_minutes
    )
    refresh_token, _, _ = token_service.create_token(
        {"sub": str(user.id)}, minutes=REFRESH_TOKEN_MINUTES
    )

    # store the refresh token so it can later be revoked (logout) and
    # validated against on every /auth/refresh call
    await token_service.store_refresh_token(
        str(user.id), refresh_token, redis, minutes=REFRESH_TOKEN_MINUTES
    )

    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


async def logout_user(access_token: str, redis: Redis) -> None:
    """
    Blocklists the current access token's jti (so it stops working
    immediately, instead of staying valid for its remaining lifetime) and
    deletes the user's stored refresh token (so they can't silently mint a
    new access token right after logging out).
    """
    try:
        payload = token_service.decode_token(access_token)
    except TokenError:
        # an already-invalid/expired token doesn't need to be blocklisted —
        # it can't be used anyway, so logout can just succeed silently
        return

    jti = payload.get("jti")
    exp = payload.get("exp")
    user_id = payload.get("sub")

    if jti and exp:
        await token_service.blocklist_token(jti, int(exp), redis)

    if user_id:
        await token_service.delete_refresh_token(user_id, redis)


async def refresh_access_token(refresh_token: str, redis: Redis) -> TokenResponse:
    """
    Exchanges a valid, non-revoked refresh token for a brand new access
    token. The refresh token itself is reused as-is here (no rotation) —
    rotating it on every refresh is a stronger pattern worth adding later,
    but this is the simpler version to start with.
    """
    try:
        payload = await token_service.verify_refresh_token(refresh_token, redis)
    except TokenError as e:
        raise ValueError(str(e))

    user_id = payload["sub"]

    access_token, _, _ = token_service.create_token(
        {"sub": user_id}, minutes=settings.jwt_expire_minutes
    )

    return TokenResponse(access_token=access_token, refresh_token=refresh_token)
