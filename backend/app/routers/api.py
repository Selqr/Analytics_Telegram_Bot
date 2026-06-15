from typing import Optional, List
from fastapi import APIRouter, Request, Query, Depends, HTTPException, status
from app.integrations.redmine_projects import get_projects, get_project
from app.schemas import (
    ProjectsListResponse,
    ProjectDetailResponse,
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectHoursResponse,
    ProjectsHoursListResponse,
    ToReviewStatsResponse
)
from app.core.auth import get_redmine_key
from app.models.database import get_db
from app.repositories import project_repository
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/api/v1", tags=["Redmine API"])


@router.get(
    "/projects",
    summary="Список проектов из Redmine",
    response_model=ProjectsListResponse,
    responses={
        400: {"description": "Неверные параметры"},
        401: {"description": "Не авторизован"},
        500: {"description": "Ошибка сервера"}
    }
)
async def get_projects_endpoint(
    redmine_key: str = Depends(get_redmine_key),
    limit: int = Query(100, ge=1, le=500, description="Максимальное количество проектов")
):
    projects = await get_projects(redmine_key, limit)
    
    return ProjectsListResponse(
        total=len(projects),
        projects=projects
    )


@router.get(
    "/projects/{project_id}",
    summary="Информация о проекте из Redmine",
    response_model=ProjectDetailResponse,
    responses={
        400: {"description": "Неверный project_id"},
        401: {"description": "Не авторизован"},
        404: {"description": "Проект не найден"},
        500: {"description": "Ошибка сервера"}
    }
)
async def get_project_endpoint(
    project_id: int,
    redmine_key: str = Depends(get_redmine_key)
):
    if project_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid project_id: must be positive integer")
    
    proj = await get_project(redmine_key, project_id)
    
    return ProjectDetailResponse(project=proj)


# ============================================
# PROJECTS CRUD (в нашей БД)
# ============================================

@router.post(
    "/db/projects",
    summary="Создать проект в локальной БД",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"description": "Неверные параметры"},
        401: {"description": "Не авторизован"},
        500: {"description": "Ошибка сервера"}
    }
)
async def create_project_endpoint(
    project_data: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(get_redmine_key)
):
    """Сохранить проект из Redmine в локальную БД с указанием expected_hours"""
    existing = await project_repository.get_project_by_redmine_id(db, project_data.redmine_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Project with redmine_id {project_data.redmine_id} already exists"
        )
    
    project = await project_repository.create_project(db, **project_data.model_dump())
    
    return ProjectResponse(
        id=project.id,
        redmine_id=project.redmine_id,
        name=project.name,
        expected_hours=float(project.expected_hours) if project.expected_hours else None,
        created_at=project.created_at.isoformat(),
        updated_at=project.updated_at.isoformat() if project.updated_at else None
    )


@router.get(
    "/db/projects",
    summary="Получить все проекты (из Redmine с локальными данными, или только локальные если Redmine недоступен)",
    response_model=List[ProjectResponse],
    responses={
        401: {"description": "Не авторизован"},
        500: {"description": "Ошибка сервера"}
    }
)
async def get_db_projects_endpoint(
    db: AsyncSession = Depends(get_db),
    redmine_key: str = Depends(get_redmine_key)
):
    # Try to get projects from Redmine first
    try:
        redmine_projects = await get_projects(redmine_key, limit=500)
        
        # Get local projects from DB
        local_projects = await project_repository.get_all_projects(db)
        local_map = {p.redmine_id: p for p in local_projects}
        
        result = []
        for rp in redmine_projects:
            rp_id = rp.get("id")
            local_p = local_map.get(rp_id)
            
            # Use local data if available, otherwise create from Redmine
            project_data = {
                "id": local_p.id if local_p else None,
                "redmine_id": rp_id,
                "name": rp.get("name"),
                "expected_hours": float(local_p.expected_hours) if local_p and local_p.expected_hours else None,
                "created_at": local_p.created_at.isoformat() if local_p else None,
                "updated_at": local_p.updated_at.isoformat() if local_p and local_p.updated_at else None
            }
            result.append(ProjectResponse(**project_data))
        
        return result
    except Exception:
        # Fallback to local only if Redmine is unreachable
        local_projects = await project_repository.get_all_projects(db)
        return [
            ProjectResponse(
                id=p.id,
                redmine_id=p.redmine_id,
                name=p.name,
                expected_hours=float(p.expected_hours) if p.expected_hours else None,
                created_at=p.created_at.isoformat(),
                updated_at=p.updated_at.isoformat() if p.updated_at else None
            )
            for p in local_projects
        ]





@router.get(
    "/db/projects/to-review",
    summary="Статистика по задачам в статусе To Review",
    response_model=ToReviewStatsResponse,
    responses={
        401: {"description": "Не авторизован"},
        404: {"description": "Проект не найден"},
        500: {"description": "Ошибка сервера"}
    }
)
async def get_to_review_stats_endpoint(
    redmine_key: str = Depends(get_redmine_key),
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine (опционально)")
):
    from app.services.workload import get_to_review_stats
    stats = await get_to_review_stats(redmine_key, redmine_project_id)
    return ToReviewStatsResponse(**stats)


@router.post(
    "/db/projects/sync",
    summary="Синхронизировать проекты из Redmine в локальную БД",
    response_model=list[ProjectResponse],
    status_code=status.HTTP_200_OK,
    responses={
        401: {"description": "Не авторизован"},
        500: {"description": "Ошибка сервера"}
    }
)
async def sync_projects_endpoint(
    redmine_key: str = Depends(get_redmine_key),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(100, ge=1, le=500, description="Максимальное количество проектов для синхронизации")
):
    """
    Синхронизирует проекты из Redmine в локальную БД:
    - Новые проекты создаются с пустым expected_hours
    - Существующие обновляются, но expected_hours сохраняется
    - Возвращает список всех синхронизированных проектов
    """
    # Получаем проекты из Redmine
    redmine_projects = await get_projects(redmine_key, limit)
    
    # Синхронизируем в БД
    synced_projects = await project_repository.sync_projects_from_redmine(db, redmine_projects)
    
    # Преобразуем в response модели
    return [
        ProjectResponse(
            id=p.id,
            redmine_id=p.redmine_id,
            name=p.name,
            expected_hours=float(p.expected_hours) if p.expected_hours else None,
            created_at=p.created_at.isoformat(),
            updated_at=p.updated_at.isoformat() if p.updated_at else None
        )
        for p in synced_projects
    ]


@router.get(
    "/db/projects/hours",
    summary="Получить метрику часов (требуемые vs затраченные) для всех проектов",
    response_model=ProjectsHoursListResponse,
    responses={
        401: {"description": "Не авторизован"},
        500: {"description": "Ошибка сервера"}
    }
)
async def get_all_projects_hours(
    redmine_key: str = Depends(get_redmine_key),
    db: AsyncSession = Depends(get_db),
    period: str = Query("month", description="Период: week, month, quarter, year"),
    redmine_project_id: Optional[int] = Query(None, description="ID проекта в Redmine для фильтрации")
):
    """Получить метрику часов для всех проектов (из Redmine, или локально если Redmine недоступен)"""
    from app.services.planning import get_all_projects_hours_metrics_from_redmine, get_all_projects_hours_metrics

    # Try with Redmine first
    try:
        # Get projects from Redmine
        redmine_projects = await get_projects(redmine_key, limit=500)
        
        # Get local projects from DB
        local_projects = await project_repository.get_all_projects(db)
        local_map = {p.redmine_id: p for p in local_projects}
        
        # Filter by redmine_project_id if provided
        if redmine_project_id:
            redmine_projects = [rp for rp in redmine_projects if rp.get("id") == redmine_project_id]
        
        metrics = await get_all_projects_hours_metrics_from_redmine(
            redmine_key, 
            redmine_projects, 
            local_map, 
            period
        )
        
        return ProjectsHoursListResponse(
            total=len(metrics),
            projects=[
                ProjectHoursResponse(**m)
                for m in metrics
            ]
        )
    except Exception:
        # Fallback to local only
        if redmine_project_id:
            db_projects = [await project_repository.get_project_by_redmine_id(db, redmine_project_id)] if await project_repository.get_project_by_redmine_id(db, redmine_project_id) else []
        else:
            db_projects = await project_repository.get_all_projects(db)
        
        metrics = await get_all_projects_hours_metrics(redmine_key, db_projects, period)
        
        return ProjectsHoursListResponse(
            total=len(metrics),
            projects=[
                ProjectHoursResponse(**m)
                for m in metrics
            ]
        )


@router.get(
    "/db/projects/{project_id}",
    summary="Получить проект из локальной БД",
    response_model=ProjectResponse,
    responses={
        401: {"description": "Не авторизован"},
        404: {"description": "Проект не найден"},
        500: {"description": "Ошибка сервера"}
    }
)
async def get_db_project_endpoint(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(get_redmine_key)
):
    project = await project_repository.get_project_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return ProjectResponse(
        id=project.id,
        redmine_id=project.redmine_id,
        name=project.name,
        expected_hours=float(project.expected_hours) if project.expected_hours else None,
        created_at=project.created_at.isoformat(),
        updated_at=project.updated_at.isoformat() if project.updated_at else None
    )


@router.put(
    "/db/projects/{project_id}",
    summary="Обновить проект в локальной БД",
    response_model=ProjectResponse,
    responses={
        400: {"description": "Неверные параметры"},
        401: {"description": "Не авторизован"},
        404: {"description": "Проект не найден"},
        500: {"description": "Ошибка сервера"}
    }
)
async def update_project_endpoint(
    project_id: int,
    project_data: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(get_redmine_key)
):
    updated_project = await project_repository.update_project(
        db, project_id, **project_data.model_dump(exclude_unset=True)
    )
    if not updated_project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return ProjectResponse(
        id=updated_project.id,
        redmine_id=updated_project.redmine_id,
        name=updated_project.name,
        expected_hours=float(updated_project.expected_hours) if updated_project.expected_hours else None,
        created_at=updated_project.created_at.isoformat(),
        updated_at=updated_project.updated_at.isoformat() if updated_project.updated_at else None
    )


@router.delete(
    "/db/projects/{project_id}",
    summary="Удалить проект из локальной БД",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"description": "Не авторизован"},
        404: {"description": "Проект не найден"},
        500: {"description": "Ошибка сервера"}
    }
)
async def delete_project_endpoint(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(get_redmine_key)
):
    success = await project_repository.delete_project(db, project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")


@router.get(
    "/db/projects/{project_id}/hours",
    summary="Получить метрику часов для одного проекта",
    response_model=ProjectHoursResponse,
    responses={
        401: {"description": "Не авторизован"},
        404: {"description": "Проект не найден"},
        500: {"description": "Ошибка сервера"}
    }
)
async def get_project_hours(
    project_id: int,
    redmine_key: str = Depends(get_redmine_key),
    db: AsyncSession = Depends(get_db),
    period: str = Query("month", description="Период: week, month, quarter, year")
):
    """Получить метрику часов для одного проекта"""
    from app.services.planning import get_project_hours_metrics
    
    db_project = await project_repository.get_project_by_id(db, project_id)
    if not db_project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    metrics = await get_project_hours_metrics(redmine_key, db_project, period)
    return ProjectHoursResponse(**metrics)
