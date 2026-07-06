import httpx
from fastapi import Request, HTTPException
from fastapi.responses import StreamingResponse


async def forward_request(
    request: Request,
    target_base_url: str,
    client: httpx.AsyncClient,
) -> StreamingResponse:
    """
    Replays the incoming request to the target downstream service and
    streams the response back to the original client.

    Takes the full request (method, path, headers, body, query params)
    and reconstructs it against the target base URL. The httpx client
    is passed in rather than created here — it's long-lived, created
    once at app startup, and shared across all requests.
    """
    # build the full downstream URL:
    # target_base_url = "http://user-service:8002"
    # request.url.path = "/users/profile"
    # result = "http://user-service:8002/users/profile"
    url = f"{target_base_url}{request.url.path}"

    # preserve query parameters (?lang=es&level=A1 etc)
    if request.url.query:
        url = f"{url}?{request.url.query}"

    # copy headers from the incoming request, but strip the host header —
    # the host header tells the server what domain it's being contacted on,
    # and if we forward the client's "host: luodingo.com" header to the
    # internal user service, it'll get confused about who it's talking to
    headers = dict(request.headers)
    headers.pop("host", None)

    # read the raw request body (could be JSON, form data, anything)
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

    # stream the response back — don't buffer it all in memory
    return StreamingResponse(
        content=downstream_response.aiter_bytes(),
        status_code=downstream_response.status_code,
        headers=dict(downstream_response.headers),
        media_type=downstream_response.headers.get("content-type"),
    )