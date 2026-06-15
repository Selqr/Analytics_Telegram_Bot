import httpx
from typing import Dict, Any, Optional
from fastapi import HTTPException, status

from app.core.config import REDMINE_URL, REDMINE_API_KEY

# Глобальный HTTP клиент
_client: Optional[httpx.AsyncClient] = None


async def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            base_url=REDMINE_URL,
            timeout=30.0,
            limits=httpx.Limits(max_keepalive_connections=20, max_connections=100)
        )
    return _client


async def close_redmine_client():
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


async def request(
    method: str,
    endpoint: str,
    redmine_key: str,
    params: Optional[Dict[str, Any]] = None,
    json: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    client = await get_client()
    
    try:
        response = await client.request(
            method=method,
            url=endpoint,
            params=params,
            json=json,
            headers={"X-Redmine-API-Key": redmine_key, "Content-Type": "application/json"}
        )
        response.raise_for_status()
        return response.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="Превышено время ожидания ответа от Redmine")
    except httpx.HTTPStatusError as e:
        status = e.response.status_code
        if status == 401:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный Redmine API ключ. Проверьте ключ в настройках")
        if status == 403:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Доступ запрещен. У вас нет прав на этот ресурс в Redmine")
        if status == 404:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ресурс не найден в Redmine")
        if status == 422:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Неверные параметры запроса к Redmine")
        if status == 429:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Превышен лимит запросов к Redmine. Попробуйте позже")
        if status >= 500:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Внутренняя ошибка Redmine сервера")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Внутренняя ошибка Redmine сервера")
    except httpx.RequestError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Не удалось подключиться к Redmine серверу: {e}")


async def get_trackers(redmine_key: str) -> Dict[str, int]:
    try:
        data = await request("GET", "trackers.json", redmine_key)
        return {t["name"].lower(): t["id"] for t in data.get("trackers", [])}
    except Exception:
        return {}


async def get_issue_statuses(redmine_key: str) -> Dict[str, Any]:
    try:
        data = await request("GET", "issue_statuses.json", redmine_key)
        statuses = data.get("issue_statuses", [])
        return {
            "closed": [str(s["id"]) for s in statuses if s.get("is_closed")],
            "all": {s["name"]: s["id"] for s in statuses}
        }
    except Exception:
        return {"closed": ["5", "6"], "all": {}}
