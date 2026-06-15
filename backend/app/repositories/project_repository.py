from typing import Optional, List, Dict, Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.projects import Project
from datetime import datetime


async def get_project_by_id(db: AsyncSession, project_id: int) -> Optional[Project]:

    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    return result.scalar_one_or_none()


async def get_project_by_redmine_id(db: AsyncSession, redmine_id: int) -> Optional[Project]:

    result = await db.execute(
        select(Project).where(Project.redmine_id == redmine_id)
    )
    return result.scalar_one_or_none()


async def get_all_projects(db: AsyncSession) -> List[Project]:
    result = await db.execute(select(Project).order_by(Project.name))
    return list(result.scalars().all())


async def create_project(
    db: AsyncSession,
    redmine_id: int,
    name: str,
    expected_hours: Optional[float] = None
) -> Project:
    
    project = Project(
        redmine_id=redmine_id,
        name=name,
        expected_hours=expected_hours
    )
    
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def update_project(
    db: AsyncSession,
    project_id: int,
    name: Optional[str] = None,
    expected_hours: Optional[float] = None
) -> Optional[Project]:

    project = await get_project_by_id(db, project_id)
    if not project:
        return None
    
    if name is not None:
        project.name = name
    if expected_hours is not None:
        project.expected_hours = expected_hours
    
    await db.commit()
    await db.refresh(project)
    return project


async def delete_project(db: AsyncSession, project_id: int) -> bool:

    project = await get_project_by_id(db, project_id)
    if not project:
        return False
    
    await db.delete(project)
    await db.commit()
    return True


async def sync_projects_from_redmine(
    db: AsyncSession,
    redmine_projects: List[Dict[str, Any]]
) -> List[Project]:

    synced_projects = []
    
    for redmine_project in redmine_projects:
        redmine_id = redmine_project.get("id")
        existing_project = await get_project_by_redmine_id(db, redmine_id)
        
        if existing_project:
            updated_project = await update_project(
                db,
                existing_project.id,
                name=redmine_project.get("name")
            )
            synced_projects.append(updated_project)
        else:
            new_project = await create_project(
                db,
                redmine_id=redmine_id,
                name=redmine_project.get("name"),
                expected_hours=None
            )
            synced_projects.append(new_project)
    
    return synced_projects
