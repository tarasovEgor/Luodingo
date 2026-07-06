from app.config import settings

ROUTE_TABLE: dict[str, str] = {
    "/auth": settings.auth_service_url,
    "/users": settings.user_service_url,
    "/courses": settings.course_service_url,
}


def get_downstream_url(path: str) -> str | None:
    """
    Given a request path like '/users/profile' or '/courses/es/units',
    returns the base URL of the service that owns that path prefix.
    Returns None if no service matches — the caller should treat this as 404.
    """
    for prefix, service_url in ROUTE_TABLE.items():
        if path.startswith(prefix):
            return service_url
    return None