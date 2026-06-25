"""
app/routers/auth.py

HTTP layer only — every function here takes a request in, calls a service
function, and either returns the response or translates a raised error into
the right HTTPException. No business logic, no SQL, no JWT handling directly.
"""

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.database import get_db
from app.redis import get_redis
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserResponse, RefreshRequest
from app.services import auth_service, token_service
from app.services.token_service import TokenError

router = APIRouter(prefix="/auth", tags=["auth"])


def get_bearer_token(authorization: str = Header(...)) -> str:
    """
    Extracts the raw token string from an 'Authorization: Bearer <token>'
    header. Shared by every route below that needs to read the caller's
    token rather than a token passed in the request body.
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    return authorization.removeprefix("Bearer ").strip()


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(data: RegisterRequest, db: AsyncSession = Depends(get_db)):
    try:
        user = await auth_service.register_user(data.email, data.password, db)
        return user
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    try:
        return await auth_service.login_user(data.email, data.password, db, redis)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.post("/logout", status_code=204)
async def logout(
    token: str = Depends(get_bearer_token),
    redis: Redis = Depends(get_redis),
):
    await auth_service.logout_user(token, redis)
    return None


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, redis: Redis = Depends(get_redis)):
    try:
        return await auth_service.refresh_access_token(data.refresh_token, redis)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.get("/me")
async def me(
    token: str = Depends(get_bearer_token),
    redis: Redis = Depends(get_redis),
):
    try:
        payload = await token_service.verify_access_token(token, redis)
    except TokenError as e:
        raise HTTPException(status_code=401, detail=str(e))

    return {"id": payload["sub"]}


@router.post("/verify-token")
async def verify_token(
    token: str = Depends(get_bearer_token),
    redis: Redis = Depends(get_redis),
):
    """
    Internal route — this is what the API Gateway will call on every
    protected request to validate a token before forwarding it onward.
    """
    try:
        payload = await token_service.verify_access_token(token, redis)
    except TokenError as e:
        raise HTTPException(status_code=401, detail=str(e))

    return {"user_id": payload["sub"]}
