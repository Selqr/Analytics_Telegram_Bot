from fastapi import Request, HTTPException, status
from fastapi.security import APIKeyHeader
from typing import Optional

# фиксированный заголовок (не из .env)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


PUBLIC_PATHS = {
    "/",
    "/health",
    "/docs",
    "/openapi.json",
    "/redoc",
    "/dashboard",
    "/favicon.svg",
    "/icons.svg",
}


async def api_key_middleware(request: Request, call_next):
    """Middleware проверки API ключа"""

    path = request.url.path

    # публичные маршруты
    if (
        path in PUBLIC_PATHS 
        or path.startswith("/static") 
        or path.startswith("/assets")
    ):
        return await call_next(request)

    # читаем ключ
    api_key = request.headers.get("X-API-Key")

    # проверка (минимальная)
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key",
        )

    # прокидываем дальше
    request.state.api_key = api_key

    return await call_next(request)


def get_redmine_key(request: Request) -> str:
    """Dependency для получения Redmine ключа из request.state"""
    api_key = getattr(request.state, "api_key", None)
    if not api_key:
        raise HTTPException(status_code=401, detail="API key required")
    return api_key


def get_api_key_scheme():
    return api_key_header