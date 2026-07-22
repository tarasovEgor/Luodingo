import uuid
from fastapi import Header, HTTPException


async def get_current_user_id(x_user_id: str = Header(...)) -> uuid.UUID:
    """
    Reads the X-User-Id header injected by the Gateway and returns it as a
    UUID. Every protected route declares this as a dependency instead of
    doing any JWT work — the Gateway already handled authentication, this
    just reads the result.
    """
    try:
        return uuid.UUID(x_user_id)
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid X-User-Id header"
        )