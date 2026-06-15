from typing import List, Dict, Any
from .redmine_client import request


async def get_projects(redmine_key: str, limit: int = 100) -> List[Dict[str, Any]]:
    data = await request("GET", "projects.json", redmine_key, params={"limit": limit})
    return data.get("projects", [])


async def get_project(redmine_key: str, project_id: int) -> Dict[str, Any]:
    data = await request("GET", f"projects/{project_id}.json", redmine_key)
    return data.get("project", {})
