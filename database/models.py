
from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    COMPLETED = "completed"


class BusinessPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class CustomerImpact(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class FDEProfile(BaseModel):
    name: str
    role: str = "Forward Deployed Engineer"
    job_description: str
    responsibilities: list[str] = Field(default_factory=list)
    technical_skills: list[str] = Field(default_factory=list)
    areas_of_ownership: list[str] = Field(default_factory=list)


class Project(BaseModel):
    project_id: str
    name: str
    customer_name: str
    business_priority: BusinessPriority
    delivery_date: Optional[date] = None
    status: str = "active"


class Dependency(BaseModel):
    description: str
    owner: str
    expected_resolution: Optional[date] = None
    is_resolved: bool = False


class Task(BaseModel):
    task_id: str
    title: str
    description: str
    project_id: str

    status: TaskStatus = TaskStatus.TODO
    business_priority: BusinessPriority
    customer_impact: CustomerImpact

    due_date: Optional[date] = None
    estimated_effort_hours: float = Field(default=1, gt=0)

    dependencies: list[Dependency] = Field(default_factory=list)
    depends_on_task_ids: list[str] = Field(default_factory=list)

    # AI-generated fields: populated later by our agents
    ai_priority_score: Optional[float] = None
    ai_recommendation: Optional[str] = None
    ai_reasoning: Optional[str] = None
