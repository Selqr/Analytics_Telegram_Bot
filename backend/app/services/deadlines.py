from typing import Optional, Dict, Any
from datetime import datetime, date
from collections import defaultdict
from .base import get_issues, get_period_range, parse_date


async def get_on_time_completion(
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
    
    closed_issues = await get_issues(redmine_key, params, use_cache=True)
    
    on_time = 0
    late = 0
    total_with_due_date = 0
    
    for issue in closed_issues:
        due_date_str = issue.get("due_date")
        closed_on_str = issue.get("closed_on")
        
        if due_date_str and closed_on_str:
            total_with_due_date += 1
            try:
                due_dt = datetime.strptime(due_date_str, "%Y-%m-%d")
                closed_dt = parse_date(closed_on_str)
                if closed_dt and closed_dt.date() <= due_dt.date():
                    on_time += 1
                else:
                    late += 1
            except Exception:
                continue
    
    on_time_percent = (on_time / total_with_due_date * 100) if total_with_due_date > 0 else 0
    
    return {
        "total_closed": len(closed_issues),
        "total_with_due_date": total_with_due_date,
        "on_time": on_time,
        "late": late,
        "on_time_percent": round(on_time_percent, 1),
        "period": period
    }


async def get_overdue_tasks(
    redmine_key: str,
    project_id: Optional[int] = None
) -> Dict[str, Any]:
    today = date.today()
    today_str = today.strftime('%Y-%m-%d')
    
    params = {
        "status_id": "open",
        "due_date": f"<={today_str}",
    }
    if project_id:
        params["project_id"] = project_id
    
    overdue_issues = await get_issues(redmine_key, params, use_cache=True)
    truly_overdue = []
    
    for issue in overdue_issues:
        due_date_str = issue.get("due_date")
        if due_date_str:
            try:
                due = datetime.strptime(due_date_str, "%Y-%m-%d").date()
                if due < today:
                    truly_overdue.append(issue)
            except ValueError:
                continue
    
    overdue_days = []
    tasks_details = []
    by_priority = defaultdict(int)
    
    for issue in truly_overdue:
        due_date_str = issue.get("due_date")
        if due_date_str:
            try:
                due = datetime.strptime(due_date_str, "%Y-%m-%d").date()
                days_overdue = (today - due).days
                overdue_days.append(days_overdue)
                priority = issue.get("priority", {}).get("name", "Unknown")
                by_priority[priority] += 1
                tasks_details.append({
                    "id": issue.get("id"),
                    "subject": issue.get("subject"),
                    "due_date": due_date_str,
                    "days_overdue": days_overdue,
                    "priority": priority,
                    "assigned_to": issue.get("assigned_to", {}).get("name", "Не назначен")
                })
            except ValueError:
                continue
    
    tasks_details.sort(key=lambda x: x["days_overdue"], reverse=True)
    avg_overdue = sum(overdue_days) / len(overdue_days) if overdue_days else 0
    
    return {
        "total": len(truly_overdue),
        "by_priority": dict(by_priority),
        "overdue_days_avg": round(avg_overdue, 1),
        "top_overdue": tasks_details[:10]
    }


async def get_lead_time(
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
    
    closed_issues = await get_issues(redmine_key, params, use_cache=True)
    lead_times = []
    
    for issue in closed_issues:
        created_str = issue.get("created_on")
        closed_str = issue.get("closed_on")
        
        if created_str and closed_str:
            try:
                created_dt = parse_date(created_str)
                closed_dt = parse_date(closed_str)
                if created_dt and closed_dt:
                    days = (closed_dt - created_dt).days
                    if days >= 0:
                        lead_times.append(days)
            except Exception:
                continue
    
    lead_times.sort()
    total = len(lead_times)
    median = lead_times[total // 2] if total > 0 else 0
    percentile_90 = lead_times[int(total * 0.9)] if total > 10 else median
    avg = sum(lead_times) / total if total > 0 else 0
    
    return {
        "count": total,
        "median_days": median,
        "p90_days": percentile_90,
        "avg_days": round(avg, 1),
        "period": period
    }
