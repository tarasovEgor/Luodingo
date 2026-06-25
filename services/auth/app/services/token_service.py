"""
app/services/token_service.py

Pure token mechanics: decoding/verifying JWTs and checking/writing the Redis
blocklist. This module knows nothing about HTTP, routers, or the User model —
it only deals with tokens and Redis. That separation is what lets the future
Gateway reuse verify_access_token() without depending on the rest of Auth.
"""

import time
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from redis.asyncio import Redis

from app.config import settings


class TokenError(Exception):
    """Raised for any invalid, expired, or revoked token."""
    pass


def create_token(data: dict, minutes: int) -> tuple[str, str, int]:
    """
    Signs a JWT and returns (token, jti, exp_timestamp).

    Returning jti and exp alongside the token itself saves the caller from
    having to immediately re-decode the token just to get values it already
    knows it just created.
    """
    jti = str(uuid.uuid4())
    expire_at = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    payload = data | {"exp": expire_at, "jti": jti}
    token = jwt.encode(payload, settings.jwt_secret, algorithm="HS256")
    return token, jti, int(expire_at.timestamp())


def decode_token(token: str) -> dict:
    """
    Decodes and verifies a JWT's signature and expiry only.
    Does NOT check the blocklist or Redis — pure JWT mechanics.

    Raises TokenError on any invalid or expired token.
    """
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise TokenError("Token has expired")
    except jwt.InvalidTokenError:
        raise TokenError("Invalid token")

    return payload


async def is_token_blocklisted(jti: str, redis: Redis) -> bool:
    """Checks whether a given jti has been blocklisted (e.g. via logout)."""
    return await redis.exists(f"blocklist:{jti}") == 1


async def blocklist_token(jti: str, exp: int, redis: Redis) -> None:
    """
    Adds a token's jti to the Redis blocklist, with a TTL matching the
    token's remaining lifetime — no point blocklisting it for longer than
    it would've been valid anyway.
    """
    ttl_seconds = exp - int(time.time())
    if ttl_seconds > 0:
        await redis.set(f"blocklist:{jti}", "1", ex=ttl_seconds)


async def verify_access_token(token: str, redis: Redis) -> dict:
    """
    The single entry point routes should use to validate an access token.
    Composes decode_token() + is_token_blocklisted().

    Returns the decoded payload on success. Raises TokenError otherwise.
    """
    payload = decode_token(token)

    jti = payload.get("jti")
    if jti and await is_token_blocklisted(jti, redis):
        raise TokenError("Token has been revoked")

    return payload


async def store_refresh_token(user_id: str, token: str, redis: Redis, minutes: int) -> None:
    """Stores a refresh token in Redis, keyed by user id, with a matching TTL."""
    await redis.set(f"refresh:{user_id}", token, ex=minutes * 60)


async def get_stored_refresh_token(user_id: str, redis: Redis) -> str | None:
    """Fetches the currently valid refresh token for a user, if any."""
    return await redis.get(f"refresh:{user_id}")


async def delete_refresh_token(user_id: str, redis: Redis) -> None:
    """Removes a user's stored refresh token — used on logout."""
    await redis.delete(f"refresh:{user_id}")


async def verify_refresh_token(token: str, redis: Redis) -> dict:
    """
    Verifies a refresh token is both cryptographically valid AND still the
    one currently stored in Redis for that user. This second check is what
    makes refresh tokens actually revocable — a logged-out user's refresh
    token will fail here even if the JWT itself hasn't expired yet, because
    logout deletes it from Redis.
    """
    payload = decode_token(token)
    user_id = payload.get("sub")

    stored_token = await get_stored_refresh_token(user_id, redis)
    if stored_token is None or stored_token != token:
        raise TokenError("Refresh token is invalid or has been revoked")

    return payload
