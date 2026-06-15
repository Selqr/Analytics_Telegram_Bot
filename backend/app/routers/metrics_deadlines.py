from fastapi import APIRouter, Query, HTTPException, Depends
from typing import Optional
from app.core.auth import get_redmine_key
from app.services import get_on_time_completion, get_overdue_tasks, get_lead_time

router = APIRouter(prefix="/api/v1/metrics", tags=["Метрики сроков и исполнения"])


@router.get("/on-time-completion", summary="Выполнение задач в срок")
async def on_time_completion_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    period: str = Query("month", pattern="^(week|month|quarter)$"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_on_time_completion(redmine_key, redmine_project_id, period)
    except Exception as e:
        raise HTTPException(500, f"Error calculating on-time completion: {str(e)}")


@router.get("/overdue-tasks", summary="Просроченные задачи")
async def overdue_tasks_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_overdue_tasks(redmine_key, redmine_project_id)
    except Exception as e:
        raise HTTPException(500, f"Error getting overdue tasks: {str(e)}")


@router.get("/lead-time", summary="Время выполнения задачи")
async def lead_time_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    period: str = Query("month", pattern="^(week|month|quarter)$"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_lead_time(redmine_key, redmine_project_id, period)
    except Exception as e:
        raise HTTPException(500, f"Error calculating lead time: {str(e)}")
