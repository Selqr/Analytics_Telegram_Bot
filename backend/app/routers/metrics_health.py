from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional
from app.core.auth import get_redmine_key
from app.services import get_project_health_score, get_dashboard_metrics
from app.schemas import HealthScoreResponse, DashboardResponse, MetricQueryParams

router = APIRouter(prefix="/api/v1/metrics", tags=["Индекс здоровья и дашборд"])


@router.get(
    "/dashboard",
    summary="Сводный дашборд со всеми метриками",
    response_model=DashboardResponse,
    responses={
        401: {},
        404: {},
        500: {}
    }
)
async def dashboard_endpoint(
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (None = все проекты)"),
    period: str = Query("month", description="Период: week/month/quarter/year или YYYY-MM-DD|YYYY-MM-DD"),
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        params = MetricQueryParams(project_id=redmine_project_id, period=period)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    try:
        return await get_dashboard_metrics(redmine_key, redmine_project_id, params.period)
    except Exception as e:
        raise HTTPException(500, f"Error calculating dashboard metrics: {str(e)}")


@router.get(
    "/health-score",
    summary="Индекс здоровья проекта",
    response_model=HealthScoreResponse,
    responses={
        401: {},
        404: {},
        500: {}
    }
)
async def health_score_endpoint(
    redmine_project_id: Optional[int] = None,
    redmine_key: str = Depends(get_redmine_key)
):
    try:
        return await get_project_health_score(redmine_key, redmine_project_id)
    except Exception as e:
        raise HTTPException(500, f"Error calculating health score: {str(e)}")
