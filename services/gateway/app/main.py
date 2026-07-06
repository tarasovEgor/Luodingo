import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI
from redis.asyncio import Redis

from app.config import settings
from app.middleware import GatewayMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = httpx.AsyncClient(
        timeout=30.0,
        transport=httpx.AsyncHTTPTransport(proxy=None),
        mounts={"http://localhost": None, "http://127.0.0.1": None}
    )
    app.state.redis = Redis.from_url(settings.redis_url, decode_responses=True)

    yield

    await app.state.http_client.aclose()
    await app.state.redis.aclose()


app = FastAPI(title="Luodingo API Gateway", lifespan=lifespan)
app.add_middleware(GatewayMiddleware)