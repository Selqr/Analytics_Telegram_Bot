"""
Pydantic схемы для валидации данных
Схемы для всех метрик и ответов API
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, List, Any
from datetime import datetime
from enum import Enum


# ============================================
# БАЗОВЫЕ СХЕМЫ
# ============================================

class ProjectBase(BaseModel):
    """Базовая схема проекта"""
    id: int
    redmine_id: int
    name: str
    expected_hours: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class ProjectCreate(BaseModel):
    """Схема для создания/обновления проекта"""
    redmine_id: int = Field(..., gt=0, description="ID проекта в Redmine")
    name: str = Field(..., min_length=1, max_length=255, description="Название проекта")
    expected_hours: Optional[float] = Field(None, ge=0, description="Требуемое количество часов за месяц")


class ProjectUpdate(BaseModel):
    """Схема для обновления проекта"""
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Название проекта")
    expected_hours: Optional[float] = Field(None, ge=0, description="Требуемое количество часов за месяц")


class ProjectResponse(BaseModel):
    """Схема ответа с информацией о проекте"""
    id: Optional[int] = None
    redmine_id: int
    name: str
    expected_hours: Optional[float] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ProjectHoursResponse(BaseModel):
    """Схема ответа с метрикой часов (требуемые vs затраченные)"""
    project_id: Optional[int] = None
    redmine_id: int
    project_name: str
    expected_hours: Optional[float] = None
    spent_hours: float = 0.0
    hours_remaining: Optional[float] = None
    completion_percent: Optional[float] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "project_id": 1,
                "redmine_id": 123,
                "project_name": "Project A",
                "expected_hours": 160.0,
                "spent_hours": 80.0,
                "hours_remaining": 80.0,
                "completion_percent": 50.0
            }
        }


class ProjectsHoursListResponse(BaseModel):
    """Список проектов с метрикой часов"""
    total: int
    projects: List[ProjectHoursResponse]
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": 1,
                "redmine_id": 123,
                "name": "Project A",
                "identifier": "project-a",
                "description": "Project description",
                "status": 1,
                "is_public": False,
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-02T00:00:00Z"
            }
        }


class ToReviewUserStats(BaseModel):
    """Статистика по пользователю в статусе To Review"""
    user: str
    task_count: int


class ToReviewStatsResponse(BaseModel):
    """Статистика по задачам в статусе To Review"""
    total_tasks: int
    by_user: List[ToReviewUserStats]
    tasks: List[Dict[str, Any]]
    
    class Config:
        json_schema_extra = {
            "example": {
                "total_tasks": 5,
                "by_user": [
                    {"user": "Иван Петров", "task_count": 3},
                    {"user": "Петр Иванов", "task_count": 2}
                ],
                "tasks": [
                    {
                        "id": 123,
                        "subject": "Задача на проверку",
                        "assigned_to": "Иван Петров",
                        "priority": "High"
                    }
                ]
            }
        }


class ProjectsListResponse(BaseModel):
    """Список проектов"""
    total: int = Field(..., ge=0, description="Количество проектов")
    projects: List[Dict[str, Any]] = Field(..., description="Список проектов")
    
    class Config:
        json_schema_extra = {
            "example": {
                "total": 2,
                "projects": [
                    {"id": 1, "name": "Project A"},
                    {"id": 2, "name": "Project B"}
                ]
            }
        }


class ProjectDetailResponse(BaseModel):
    """Детальная информация о проекте"""
    project: Dict[str, Any] = Field(..., description="Информация о проекте")
    
    class Config:
        json_schema_extra = {
            "example": {
                "project": {
                    "id": 1,
                    "name": "Project A"
                }
            }
        }


class HealthStatus(str, Enum):
    """Статусы здоровья проекта"""
    EXCELLENT = "excellent"
    WARNING = "warning"
    CRITICAL = "critical"


class PeriodType(str, Enum):
    """Типы периодов для метрик"""
    WEEK = "week"
    MONTH = "month"
    QUARTER = "quarter"
    YEAR = "year"
    CUSTOM = "custom"


# ============================================
# HEALTH METRICS
# ============================================

class HealthScoreResponse(BaseModel):
    """Схема ответа индекса здоровья проекта"""
    score: float = Field(..., ge=0, le=100, description="Индекс здоровья от 0 до 100")
    status: HealthStatus = Field(..., description="Статус проекта")
    status_text: str = Field(..., description="Текстовое описание статуса")
    factors: List[str] = Field(default_factory=list, description="Факторы, влияющие на здоровье")
    recommendations: List[str] = Field(default_factory=list, description="Рекомендации по улучшению")

    class Config:
        json_schema_extra = {
            "example": {
                "score": 85.5,
                "status": "excellent",
                "status_text": "🟢 Проект под контролем",
                "factors": [],
                "recommendations": ["Продолжайте в том же духе"]
            }
        }


# ============================================
# WORKLOAD METRICS
# ============================================

class BacklogResponse(BaseModel):
    """Бэклог: открытые задачи"""
    total: int = Field(..., ge=0, description="Общее количество открытых задач")
    open: int = Field(..., ge=0, description="Новые задачи")
    in_progress: int = Field(..., ge=0, description="Задачи в работе")
    by_status: Dict[str, int] = Field(default_factory=dict, description="Распределение по статусам")
    by_priority: Dict[str, int] = Field(default_factory=dict, description="Распределение по приоритетам")


class BacklogChangeResponse(BaseModel):
    """Изменение бэклога за период"""
    new_tasks: int = Field(..., ge=0, description="Новые задачи")
    closed_tasks: int = Field(..., ge=0, description="Закрытые задачи")
    change: int = Field(..., description="Изменение (+ рост, - снижение)")
    trend: str = Field(..., description="Тренд: increasing/decreasing/stable")


class InflowRatioResponse(BaseModel):
    """Коэффициент притока задач"""
    new_tasks: int = Field(..., ge=0)
    closed_tasks: int = Field(..., ge=0)
    ratio: float = Field(..., description="Отношение новых к закрытым")
    interpretation: str = Field(..., description="Интерпретация коэффициента")


class VelocityResponse(BaseModel):
    """Скорость выполнения задач"""
    total_closed: int = Field(..., ge=0, description="Всего закрыто задач")
    closed_per_day: Dict[str, int] = Field(default_factory=dict, description="По дням")
    by_week: Dict[str, int] = Field(default_factory=dict, description="По неделям")
    avg_per_day: float = Field(..., ge=0, description="Средняя скорость в день")


class OldTasksResponse(BaseModel):
    """Статистика старых задач"""
    total_open: int = Field(..., ge=0, description="Всего открытых задач")
    older_30_days: int = Field(..., ge=0, description="Старше 30 дней")
    older_90_days: int = Field(..., ge=0, description="Старше 90 дней")
    older_180_days: int = Field(..., ge=0, description="Старше 180 дней")


# ============================================
# DEADLINE METRICS
# ============================================

class OnTimeCompletionResponse(BaseModel):
    """Выполнение в срок"""
    total_with_due_date: int = Field(..., ge=0, description="Задач со сроком")
    on_time: int = Field(..., ge=0, description="Выполнено в срок")
    late: int = Field(..., ge=0, description="Выполнено с опозданием")
    on_time_percent: float = Field(..., ge=0, le=100, description="Процент в срок")


class OverdueTasksResponse(BaseModel):
    """Просроченные задачи"""
    total: int = Field(..., ge=0, description="Всего просроченных")
    tasks: List[Dict[str, Any]] = Field(default_factory=list, description="Список задач")
    by_priority: Dict[str, int] = Field(default_factory=dict, description="По приоритетам")
    avg_overdue_days: float = Field(..., ge=0, description="Средняя просрочка в днях")


class LeadTimeResponse(BaseModel):
    """Время выполнения задачи"""
    avg_days: float = Field(..., ge=0, description="Среднее время в днях")
    median_days: float = Field(..., ge=0, description="Медианное время")
    total_analyzed: int = Field(..., ge=0, description="Проанализировано задач")


# ============================================
# PLANNING METRICS
# ============================================

class TimeTrackingResponse(BaseModel):
    """Статистика по времени"""
    total_hours: float = Field(..., ge=0, description="Всего часов")
    avg_hours_per_day: float = Field(..., ge=0, description="Среднее в день")
    by_activity: Dict[str, float] = Field(default_factory=dict, description="По видам деятельности")
    by_tracker: Dict[str, float] = Field(default_factory=dict, description="По типам задач")
    by_priority: Dict[str, float] = Field(default_factory=dict, description="По приоритетам задач")
    user_detailed: List[Dict[str, Any]] = Field(default_factory=list, description="Детализация по пользователям")


class WorkloadDistributionResponse(BaseModel):
    """Распределение нагрузки"""
    total_users: int = Field(..., ge=0, description="Всего пользователей")
    workload: List[Dict[str, Any]] = Field(default_factory=list, description="Нагрузка по пользователям")


class EstimationAccuracyResponse(BaseModel):
    """Точность оценок"""
    total_analyzed: int = Field(..., ge=0, description="Проанализировано задач")
    accurate: int = Field(..., ge=0, description="Точные оценки (±20%)")
    underestimated: int = Field(..., ge=0, description="Недооценено")
    overestimated: int = Field(..., ge=0, description="Переоценено")
    accuracy_rate: float = Field(..., ge=0, le=100, description="Процент точности")
    avg_deviation_percent: float = Field(..., description="Среднее отклонение %")


class UnassignedTasksResponse(BaseModel):
    """Задачи без исполнителя"""
    total: int = Field(..., ge=0, description="Всего задач")
    tasks: List[Dict[str, Any]] = Field(default_factory=list, description="Список задач")


class TasksWithoutDueDateResponse(BaseModel):
    """Задачи без срока"""
    total: int = Field(..., ge=0, description="Всего задач")
    open: int = Field(..., ge=0, description="Открытых")
    in_progress: int = Field(..., ge=0, description="В работе")





# ============================================
# DASHBOARD
# ============================================

class DashboardResponse(BaseModel):
    """Сводный дашборд со всеми метриками"""
    health_score: HealthScoreResponse
    backlog: Dict[str, Any]
    backlog_change: Dict[str, Any]
    inflow_ratio: Dict[str, Any]
    velocity: Dict[str, Any]
    old_tasks: Dict[str, Any]
    on_time_completion: Dict[str, Any]
    overdue_tasks: Dict[str, Any]
    lead_time: Dict[str, Any]
    time_tracking_stats: Dict[str, Any]
    workload_distribution: Dict[str, Any]
    unassigned_tasks: Dict[str, Any]
    tasks_without_due_date: Dict[str, Any]
    estimation_accuracy: Dict[str, Any]
    
    class Config:
        json_schema_extra = {
            "example": {
                "health_score": {
                    "score": 85.5,
                    "status": "excellent",
                    "status_text": "🟢 Проект под контролем",
                    "factors": [],
                    "recommendations": ["Продолжайте в том же духе"]
                },
                "backlog": {"total": 50},
                "backlog_change": {},
                "inflow_ratio": {},
                "velocity": {},
                "old_tasks": {},
                "on_time_completion": {},
                "overdue_tasks": {},
                "lead_time": {},
                "time_tracking_stats": {},
                "workload_distribution": {},
                "unassigned_tasks": {},
                "tasks_without_due_date": {},
                "estimation_accuracy": {}
            }
        }


# ============================================
# REQUEST SCHEMAS
# ============================================

class ProjectQueryParams(BaseModel):
    """Параметры запроса списка проектов"""
    limit: int = Field(default=100, ge=1, le=500, description="Максимум проектов")
    
    @field_validator('limit')
    @classmethod
    def validate_limit(cls, v: int) -> int:
        if v > 500:
            raise ValueError('Limit cannot exceed 500')
        return v


class MetricQueryParams(BaseModel):
    """Параметры запроса метрик"""
    project_id: Optional[int] = Field(None, description="ID проекта (None = все проекты)")
    period: str = Field(default="month", description="Период: week/month/quarter/year/custom")
    
    @field_validator('period')
    @classmethod
    def validate_period(cls, v: str) -> str:
        # Поддержка кастомного периода: "2024-01-01|2024-12-31"
        if "|" in v:
            try:
                start, end = v.split("|")
                datetime.strptime(start, "%Y-%m-%d")
                datetime.strptime(end, "%Y-%m-%d")
                return v
            except ValueError:
                raise ValueError('Custom period must be in format: YYYY-MM-DD|YYYY-MM-DD')
        
        valid_periods = ["week", "month", "quarter", "year"]
        if v not in valid_periods:
            raise ValueError(f'Period must be one of: {", ".join(valid_periods)} or custom format')
        return v


