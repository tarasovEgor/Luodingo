import httpx
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings
from app.routes import get_downstream_url
from app.rate_limit import check_rate_limit
from app.proxy import forward_request


# these paths are public — no token required
PUBLIC_PATHS = {"/auth/register", "/auth/login"}

class GatewayMiddleware(BaseHTTPMiddleware):
    """
    Runs on every incoming request. Responsibilities in order:
    1. Rate limiting — reject abusive IPs before doing any real work
    2. Routing — figure out which service owns this path
    3. Token validation — for protected routes, verify with Auth
    4. Header injection — add X-User-Id so downstream services know who's asking
    5. Forwarding — hand off to proxy.py
    """
    
    async def dispatch(self, request: Request, call_next):
        # read shared resources from app.state at request time,
        # not at middleware construction time
        http_client = request.app.state.http_client
        redis = request.app.state.redis

        # --- step 1: rate limiting ---
        client_ip = request.client.host
        try:
            await check_rate_limit(client_ip, redis)
        except HTTPException as e:
            return JSONResponse(
                status_code=e.status_code,
                content={"detail": e.detail}
            )

        # --- step 2: routing ---
        target_url = get_downstream_url(request.url.path)
        if target_url is None:
            return JSONResponse(
                status_code=404,
                content={"detail": "Route not found"}
            )

        # --- step 3: token validation ---
        if request.url.path not in PUBLIC_PATHS:
            auth_header = request.headers.get("authorization")
            if not auth_header or not auth_header.startswith("Bearer "):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Authorization header missing or malformed"}
                )

            try:
                verify_response = await http_client.post(
                    f"{settings.auth_service_url}/auth/verify-token",
                    headers={"authorization": auth_header},
                )
            except httpx.ConnectError:
                return JSONResponse(
                    status_code=503,
                    content={"detail": "Auth service unavailable"}
                )

            if verify_response.status_code != 200:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Invalid or expired token"}
                )

            # --- step 4: inject X-User-Id ---
            user_id = verify_response.json().get("user_id")
            headers = dict(request.headers)
            headers["x-user-id"] = user_id
            request.scope["headers"] = [
                (k.lower().encode(), v.encode())
                for k, v in headers.items()
            ]

        # --- step 5: forward ---
        return await forward_request(request, target_url, http_client)