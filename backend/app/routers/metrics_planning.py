from fastapi import APIRouter, Query, HTTPException, Depends
from typing import Optional
from app.core.auth import get_redmine_key
from app.services import (
    get_estimation_accuracy,
    get_time_tracking_stats,
    get_workload_distribution,
    get_unassigned_tasks,
    get_tasks_without_due_date
)

router = APIRouter(prefix="/api/v1/metrics", tags=["Метрики планирования и управления"])


@router.get("/estimation-accuracy", summary="Точность оценки трудозатрат")
async def estimation_accuracy_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    period: str = Query("month", pattern="^(week|month|quarter)$"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_estimation_accuracy(redmine_key, redmine_project_id, period)
    except Exception as e:
        raise HTTPException(500, f"Error calculating estimation accuracy: {str(e)}")


@router.get("/time-tracking", summary="Статистика учета времени")
async def time_tracking_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    period: str = Query("month", pattern="^(week|month|quarter)$"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_time_tracking_stats(redmine_key, redmine_project_id, period)
    except Exception as e:
        raise HTTPException(500, f"Error getting time tracking stats: {str(e)}")


@router.get("/workload-distribution", summary="Распределение нагрузки по команде")
async def workload_distribution_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_workload_distribution(redmine_key, redmine_project_id)
    except Exception as e:
        raise HTTPException(500, f"Error getting workload distribution: {str(e)}")


@router.get("/unassigned-tasks", summary="Неназначенные задачи")
async def unassigned_tasks_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_unassigned_tasks(redmine_key, redmine_project_id)
    except Exception as e:
        raise HTTPException(500, f"Error getting unassigned tasks: {str(e)}")


@router.get("/tasks-without-due-date", summary="Задачи без срока выполнения")
async def tasks_without_due_date_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_tasks_without_due_date(redmine_key, redmine_project_id)
    except Exception as e:
        raise HTTPException(500, f"Error getting tasks without due date: {str(e)}")
