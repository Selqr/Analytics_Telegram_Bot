from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timedelta, timezone
import asyncio
from app.integrations.redmine_client import request


_cache: Dict[str, Tuple[Any, datetime]] = {}


def _get_cache_key(endpoint: str, params: dict, redmine_key: str) -> str:
    key_prefix = redmine_key[:8]
    param_str = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
    return f"{key_prefix}:{endpoint}?{param_str}"


def _get_from_cache(cache_key: str, ttl: int = 300) -> Optional[Any]:
    if cache_key in _cache:
        cached_data, timestamp = _cache[cache_key]
        if (datetime.now(timezone.utc) - timestamp).total_seconds() < ttl:
            return cached_data
        else:
            del _cache[cache_key]
    return None


def _set_cache(cache_key: str, data: Any):
    _cache[cache_key] = (data, datetime.now(timezone.utc))
    if len(_cache) > 100:
        oldest_keys = sorted(_cache.items(), key=lambda x: x[1][1])[:20]
        for key, _ in oldest_keys:
            del _cache[key]


def clear_cache():
    _cache.clear()


async def get_issues(
    redmine_key: str,
    params: Optional[dict] = None,
    max_results: int = 1000,
    use_cache: bool = True
) -> List[dict]:
    if params is None:
        params = {}
    
    cache_key = _get_cache_key("issues.json", params, redmine_key)
    
    if use_cache:
        cached = _get_from_cache(cache_key)
        if cached is not None:
            return cached
    
    all_issues = []
    limit = 100
    default_params = {"limit": limit, "offset": 0}
    default_params.update(params)
    
    try:
        default_params["offset"] = 0
        data = await request("GET", "issues.json", redmine_key, params=default_params)
        total_count = data.get("total_count", 0)
        issues = data.get("issues", [])
        all_issues.extend(issues)
        
        actual_total = min(total_count, max_results)
        
        if len(all_issues) >= actual_total:
            _set_cache(cache_key, all_issues)
            return all_issues
        
        remaining_pages = []
        offset = limit
        while offset < actual_total:
            remaining_pages.append(offset)
            offset += limit
        
        for i in range(0, len(remaining_pages), 5):
            batch = remaining_pages[i:i+5]
            
            async def fetch_page(page_offset: int):
                page_params = default_params.copy()
                page_params["offset"] = page_offset
                try:
                    page_data = await request("GET", "issues.json", redmine_key, params=page_params)
                    return page_data.get("issues", [])
                except Exception:
                    return []
            
            batch_results = await asyncio.gather(*[fetch_page(offset) for offset in batch])
            for result in batch_results:
                all_issues.extend(result)
            
            if len(all_issues) >= actual_total:
                break
        
        _set_cache(cache_key, all_issues)
        
    except Exception:
        pass
    
    return all_issues


async def get_time_entries(
    redmine_key: str,
    params: Optional[dict] = None,
    max_results: int = 1000,
    use_cache: bool = True
) -> List[dict]:
    if params is None:
        params = {}
    
    cache_key = _get_cache_key("time_entries.json", params, redmine_key)
    
    if use_cache:
        cached = _get_from_cache(cache_key)
        if cached is not None:
            return cached
    
    all_entries = []
    limit = 100
    default_params = {"limit": limit, "offset": 0}
    default_params.update(params)
    
    try:
        default_params["offset"] = 0
        data = await request("GET", "time_entries.json", redmine_key, params=default_params)
        total_count = data.get("total_count", 0)
        entries = data.get("time_entries", [])
        all_entries.extend(entries)
        
        actual_total = min(total_count, max_results)
        
        if len(all_entries) >= actual_total:
            _set_cache(cache_key, all_entries)
            return all_entries
        
        remaining_pages = []
        offset = limit
        while offset < actual_total:
            remaining_pages.append(offset)
            offset += limit
        
        for i in range(0, len(remaining_pages), 5):
            batch = remaining_pages[i:i+5]
            
            async def fetch_page(page_offset: int):
                page_params = default_params.copy()
                page_params["offset"] = page_offset
                try:
                    page_data = await request("GET", "time_entries.json", redmine_key, params=page_params)
                    return page_data.get("time_entries", [])
                except Exception:
                    return []
            
            batch_results = await asyncio.gather(*[fetch_page(offset) for offset in batch])
            for result in batch_results:
                all_entries.extend(result)
            
            if len(all_entries) >= actual_total:
                break
        
        _set_cache(cache_key, all_entries)
        
    except Exception:
        pass
    
    return all_entries


def get_period_range(period: str) -> Tuple[datetime, datetime]:
    today = datetime.now(timezone.utc).date()
    if period == "week":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
    elif period == "month":
        start = today.replace(day=1)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1) - timedelta(days=1)
        else:
            end = start.replace(month=start.month + 1) - timedelta(days=1)
    elif period == "quarter":
        quarter = (today.month - 1) // 3
        start = today.replace(month=quarter * 3 + 1, day=1)
        if start.month == 10:
            end = start.replace(year=start.year + 1, month=1) - timedelta(days=1)
        else:
            end = start.replace(month=start.month + 3) - timedelta(days=1)
    elif period == "year":
        start = today.replace(month=1, day=1)
        end = today.replace(month=12, day=31)
    else:
        if "|" in period:
            start_str, end_str = period.split("|")
            start = datetime.strptime(start_str, "%Y-%m-%d").date()
            end = datetime.strptime(end_str, "%Y-%m-%d").date()
        else:
            start = today
            end = today
    return (
        datetime.combine(start, datetime.min.time(), tzinfo=timezone.utc), 
        datetime.combine(end, datetime.max.time(), tzinfo=timezone.utc)
    )


def parse_date(date_str: str) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except Exception:
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except Exception:
            return None
