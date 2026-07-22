import httpx
from fastapi import Request, HTTPException
from fastapi.responses import StreamingResponse


async def forward_request(
    request: Request,
    target_base_url: str,
    client: httpx.AsyncClient,
    extra_headers: dict | None = None,
) -> StreamingResponse:
    """
    Replays the incoming request to the target downstream service and
    streams the response back. extra_headers are merged in after the
    original headers, so they take precedence — this is how X-User-Id
    gets injected without relying on scope mutation.
    """
    url = f"{target_base_url}{request.url.path}"

    if request.url.query:
        url = f"{url}?{request.url.query}"

    headers = dict(request.headers)
    headers.pop("host", None)

    if extra_headers:
        headers.update(extra_headers)

    body = await request.body()

    try:
        downstream_response = await client.request(
            method=request.method,
            url=url,
            headers=headers,
            content=body,
        )
    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="Downstream service is unavailable"
        )

    return StreamingResponse(
        content=downstream_response.aiter_bytes(),
        status_code=downstream_response.status_code,
        headers=dict(downstream_response.headers),
        media_type=downstream_response.headers.get("content-type"),
    )