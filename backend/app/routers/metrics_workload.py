from fastapi import APIRouter, Query, HTTPException, Depends
from typing import Optional
from app.core.auth import get_redmine_key
from app.services import (
    get_backlog,
    get_backlog_change,
    get_inflow_ratio,
    get_velocity,
    get_old_tasks
)

router = APIRouter(prefix="/api/v1/metrics", tags=["Метрики нагрузки и объема работы"])


@router.get("/backlog", summary="Бэклог - количество открытых задач")
async def backlog_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_backlog(redmine_key, redmine_project_id)
    except Exception as e:
        raise HTTPException(500, f"Error getting backlog: {str(e)}")


@router.get("/backlog-change", summary="Изменение бэклога за период")
async def backlog_change_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    period: str = Query("week", pattern="^(week|month|quarter)$"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_backlog_change(redmine_key, redmine_project_id, period)
    except Exception as e:
        raise HTTPException(500, f"Error calculating backlog change: {str(e)}")


@router.get("/inflow-ratio", summary="Коэффициент притока задач")
async def inflow_ratio_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    period: str = Query("week", pattern="^(week|month|quarter)$"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_inflow_ratio(redmine_key, redmine_project_id, period)
    except Exception as e:
        raise HTTPException(500, f"Error calculating inflow ratio: {str(e)}")


@router.get("/velocity", summary="Скорость выполнения задач")
async def velocity_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    period: str = Query("week", pattern="^(week|month|quarter)$"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_velocity(redmine_key, redmine_project_id, period)
    except Exception as e:
        raise HTTPException(500, f"Error calculating velocity: {str(e)}")


@router.get("/old-tasks", summary="Старые задачи")
async def old_tasks_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_old_tasks(redmine_key, redmine_project_id)
    except Exception as e:
        raise HTTPException(500, f"Error getting old tasks: {str(e)}")
