from typing import Optional, Dict, Any, List
from collections import defaultdict
from .base import get_issues, get_time_entries, get_period_range
import asyncio


async def get_time_tracking_stats(
    redmine_key: str,
    project_id: Optional[int] = None,
    period: str = "month"
) -> Dict[str, Any]:
    start_date, end_date = get_period_range(period)
    
    params = {
        "from": start_date.strftime("%Y-%m-%d"),
        "to": end_date.strftime("%Y-%m-%d"),
    }
    if project_id:
        params["project_id"] = project_id
    
    time_entries = await get_time_entries(redmine_key, params, use_cache=True)
    
    total_hours = 0
    by_user = defaultdict(float)
    by_activity = defaultdict(float)
    user_detailed = defaultdict(lambda: {"total": 0, "activities": defaultdict(float)})
    issue_time_map = defaultdict(float)
    issues_with_time = set()
    
    for entry in time_entries:
        hours = entry.get("hours", 0)
        total_hours += hours
        
        user = entry.get("user", {}).get("name", "Unknown")
        by_user[user] += hours
        
        activity = entry.get("activity", {}).get("name", "Unknown")
        by_activity[activity] += hours
        
        user_detailed[user]["total"] += hours
        user_detailed[user]["activities"][activity] += hours
        
        issue_id = entry.get("issue", {}).get("id")
        if issue_id:
            issues_with_time.add(issue_id)
            issue_time_map[issue_id] += hours
            
    by_tracker = defaultdict(float)
    by_priority = defaultdict(float)
    detailed_tasks = []
    
    if issues_with_time:
        issue_ids_list = list(issues_with_time)
        chunk_size = 100
        for i in range(0, len(issue_ids_list), chunk_size):
            chunk = issue_ids_list[i:i + chunk_size]
            issues_params = {"issue_id": ",".join(map(str, chunk)), "status_id": "*"}
            chunk_issues = await get_issues(redmine_key, issues_params, use_cache=True)
            for issue in chunk_issues:
                issue_id = issue.get("id")
                tracker_name = issue.get("tracker", {}).get("name", "Unknown")
                priority_name = issue.get("priority", {}).get("name", "Unknown")
                subject = issue.get("subject", "Unknown")
                
                time_spent = issue_time_map.get(issue_id, 0)
                by_tracker[tracker_name] += time_spent
                by_priority[priority_name] += time_spent
                
                detailed_tasks.append({
                    "id": issue_id,
                    "subject": subject,
                    "tracker": tracker_name,
                    "priority": priority_name,
                    "time_spent": round(time_spent, 1)
                })
    
    days_in_period = (end_date - start_date).days or 1
    avg_hours_per_day = total_hours / days_in_period
    
    top_users = sorted(by_user.items(), key=lambda x: x[1], reverse=True)[:10]
    
    user_detailed_list = []
    for user_name, data in sorted(user_detailed.items(), key=lambda x: x[1]["total"], reverse=True):
        user_data = {"name": user_name, "total": round(data["total"], 1)}
        for act, h in data["activities"].items():
            user_data[act] = round(h, 1)
        user_detailed_list.append(user_data)
    
    return {
        "total_hours": round(total_hours, 1),
        "total_entries": len(time_entries),
        "issues_tracked": len(issues_with_time),
        "avg_hours_per_day": round(avg_hours_per_day, 1),
        "by_user": dict(by_user),
        "by_activity": dict(by_activity),
        "by_tracker": dict(by_tracker),
        "by_priority": dict(by_priority),
        "user_detailed": user_detailed_list,
        "detailed_tasks": sorted(detailed_tasks, key=lambda x: x["time_spent"], reverse=True),
        "top_users": [{"name": name, "hours": round(hours, 1)} for name, hours in top_users],
        "period": period
    }


async def get_workload_distribution(
    redmine_key: str,
    project_id: Optional[int] = None
) -> Dict[str, Any]:
    params = {"status_id": "open"}
    if project_id:
        params["project_id"] = project_id
    
    open_issues = await get_issues(redmine_key, params, use_cache=True)
    
    by_user = defaultdict(lambda: {"count": 0, "estimated_hours": 0, "tasks": []})
    unassigned = 0
    
    for issue in open_issues:
        assigned_to = issue.get("assigned_to")
        if assigned_to:
            user_name = assigned_to.get("name", "Unknown")
            by_user[user_name]["count"] += 1
            
            estimated = issue.get("estimated_hours", 0) or 0
            by_user[user_name]["estimated_hours"] += estimated
            
            by_user[user_name]["tasks"].append({
                "id": issue.get("id"),
                "subject": issue.get("subject", "")[:50],
                "priority": issue.get("priority", {}).get("name", ""),
                "estimated_hours": estimated
            })
        else:
            unassigned += 1
    
    workload = []
    for user, data in by_user.items():
        workload.append({
            "user": user,
            "active_tasks": data["count"],
            "estimated_hours": round(data["estimated_hours"], 1),
            "avg_hours_per_task": round(data["estimated_hours"] / data["count"], 1) if data["count"] > 0 else 0,
            "top_tasks": data["tasks"][:5]
        })
    
    workload.sort(key=lambda x: x["active_tasks"], reverse=True)
    
    return {
        "total_users": len(by_user),
        "unassigned_tasks": unassigned,
        "workload": workload[:20],
        "avg_tasks_per_user": round(sum(u["active_tasks"] for u in workload) / len(workload), 1) if workload else 0
    }


async def get_estimation_accuracy(
    redmine_key: str,
    project_id: Optional[int] = None,
    period: str = "month"
) -> Dict[str, Any]:
    start_date, end_date = get_period_range(period)
    
    params = {
        "closed_on": f">={start_date.strftime('%Y-%m-%d')}",
        "status_id": "closed",
    }
    if project_id:
        params["project_id"] = project_id
    
    time_params = {
        "from": start_date.strftime('%Y-%m-%d'),
        "to": end_date.strftime('%Y-%m-%d'),
    }
    if project_id:
        time_params["project_id"] = project_id
    
    closed_issues, time_entries = await asyncio.gather(
        get_issues(redmine_key, params, use_cache=True),
        get_time_entries(redmine_key, time_params, use_cache=True)
    )
    
    actual_hours_by_issue = defaultdict(float)
    for entry in time_entries:
        issue_id = entry.get("issue", {}).get("id")
        if issue_id:
            actual_hours_by_issue[issue_id] += entry.get("hours", 0)
    
    deviations = []
    underestimated = 0
    overestimated = 0
    accurate = 0
    total_analyzed = 0
    
    for issue in closed_issues:
        estimated = issue.get("estimated_hours", 0) or 0
        actual = actual_hours_by_issue.get(issue.get("id"), 0)
        
        if estimated > 0 and actual > 0:
            total_analyzed += 1
            deviation = (actual - estimated) / estimated * 100
            deviations.append(deviation)
            
            if abs(deviation) <= 20:
                accurate += 1
            elif deviation > 20:
                underestimated += 1
            else:
                overestimated += 1
    
    accuracy_rate = (accurate / total_analyzed * 100) if total_analyzed > 0 else 0
    avg_deviation = sum(deviations) / len(deviations) if deviations else 0
    
    return {
        "total_analyzed": total_analyzed,
        "accurate": accurate,
        "underestimated": underestimated,
        "overestimated": overestimated,
        "accuracy_rate": round(accuracy_rate, 1),
        "avg_deviation_percent": round(avg_deviation, 1),
        "period": period
    }


async def get_unassigned_tasks(
    redmine_key: str,
    project_id: Optional[int] = None
) -> Dict[str, Any]:
    params = {"status_id": "open"}
    if project_id:
        params["project_id"] = project_id
    
    open_issues = await get_issues(redmine_key, params, use_cache=True)
    
    unassigned = []
    for issue in open_issues:
        if not issue.get("assigned_to"):
            unassigned.append({
                "id": issue.get("id"),
                "subject": issue.get("subject", ""),
                "priority": issue.get("priority", {}).get("name", "Unknown"),
                "tracker": issue.get("tracker", {}).get("name", "Unknown"),
                "created_on": issue.get("created_on")
            })
    
    return {
        "count": len(unassigned),
        "tasks": unassigned[:50]
    }


async def get_tasks_without_due_date(
    redmine_key: str,
    project_id: Optional[int] = None
) -> Dict[str, Any]:
    params = {"status_id": "open"}
    if project_id:
        params["project_id"] = project_id
    
    open_issues = await get_issues(redmine_key, params, use_cache=True)
    
    without_due = []
    for issue in open_issues:
        if not issue.get("due_date"):
            without_due.append({
                "id": issue.get("id"),
                "subject": issue.get("subject", ""),
                "priority": issue.get("priority", {}).get("name", "Unknown"),
                "assigned_to": issue.get("assigned_to", {}).get("name", "Unassigned"),
                "created_on": issue.get("created_on")
            })
    
    return {
        "count": len(without_due),
        "tasks": without_due[:50]
    }


async def get_spent_hours_for_project(
    redmine_key: str,
    redmine_project_id: int,
    period: str = "month"
) -> float:
    """Получить затраченные часы для проекта за период"""
    from .base import get_time_entries, get_period_range
    
    start_date, end_date = get_period_range(period)
    
    params = {
        "project_id": redmine_project_id,
        "from": start_date.strftime("%Y-%m-%d"),
        "to": end_date.strftime("%Y-%m-%d")
    }
    
    time_entries = await get_time_entries(redmine_key, params)
    
    total_hours = sum(entry.get("hours", 0) for entry in time_entries)
    return total_hours


async def get_project_hours_metrics(
    redmine_key: str,
    db_project,
    period: str = "month"
) -> dict:
    """Получить метрику часов для одного проекта"""
    spent_hours = await get_spent_hours_for_project(
        redmine_key,
        db_project.redmine_id,
        period
    )
    
    expected_hours = float(db_project.expected_hours) if db_project.expected_hours else None
    hours_remaining = None
    completion_percent = None
    
    if expected_hours is not None:
        hours_remaining = expected_hours - spent_hours
        if expected_hours > 0:
            completion_percent = min((spent_hours / expected_hours) * 100, 100.0)
    
    return {
        "project_id": db_project.id,
        "redmine_id": db_project.redmine_id,
        "project_name": db_project.name,
        "expected_hours": expected_hours,
        "spent_hours": spent_hours,
        "hours_remaining": hours_remaining,
        "completion_percent": completion_percent
    }


async def get_redmine_project_hours_metrics(
    redmine_key: str,
    redmine_project,
    local_project,
    period: str = "month"
) -> dict:
    """Получить метрику часов для одного Redmine проекта"""
    spent_hours = await get_spent_hours_for_project(
        redmine_key,
        redmine_project.get("id"),
        period
    )
    
    expected_hours = float(local_project.expected_hours) if local_project and local_project.expected_hours else None
    hours_remaining = None
    completion_percent = None
    
    if expected_hours is not None:
        hours_remaining = expected_hours - spent_hours
        if expected_hours > 0:
            completion_percent = min((spent_hours / expected_hours) * 100, 100.0)
    
    return {
        "project_id": local_project.id if local_project else None,
        "redmine_id": redmine_project.get("id"),
        "project_name": redmine_project.get("name"),
        "expected_hours": expected_hours,
        "spent_hours": spent_hours,
        "hours_remaining": hours_remaining,
        "completion_percent": completion_percent
    }


async def get_all_projects_hours_metrics_from_redmine(
    redmine_key: str,
    redmine_projects,
    local_project_map,
    period: str = "month"
) -> List[dict]:
    """Получить метрику часов для всех Redmine проектов"""
    tasks = []
    for rp in redmine_projects:
        lp = local_project_map.get(rp.get("id"))
        task = asyncio.create_task(get_redmine_project_hours_metrics(redmine_key, rp, lp, period))
        tasks.append(task)
    results = await asyncio.gather(*tasks)
    return results


async def get_all_projects_hours_metrics(
    redmine_key: str,
    db_projects: list,
    period: str = "month"
) -> list:
    """Получить метрику часов для всех проектов"""
    metrics = []
    for project in db_projects:
        project_metrics = await get_project_hours_metrics(
            redmine_key,
            project,
            period
        )
        metrics.append(project_metrics)
    return metrics
