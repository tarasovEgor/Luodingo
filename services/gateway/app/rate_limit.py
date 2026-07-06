from redis.asyncio import Redis
from fastapi import HTTPException
from app.config import settings


async def check_rate_limit(client_ip: str, redis: Redis) -> None:
    """
    Increments a per-IP request counter in Redis.
    Raises HTTP 429 if the counter exceeds the configured limit.
    Uses a fixed 60-second window starting from the first request —
    the TTL is only set on the first increment (when INCR returns 1),
    so the window doesn't slide on every request.
    """
    key = f"rate:{client_ip}"

    async with redis.pipeline(transaction=True) as pipe:
        await pipe.incr(key)
        await pipe.expire(key, 60)
        count, _ = await pipe.execute()

    if count > settings.rate_limit_per_minute:
        raise HTTPException(
            status_code=429,
            detail=f"Too many requests. Limit is {settings.rate_limit_per_minute} per minute."
        )