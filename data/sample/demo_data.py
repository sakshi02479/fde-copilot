
from database.models import (
    FDEProfile,
    Project,
    Task,
    Dependency,
    BusinessPriority,
    CustomerImpact,
    TaskStatus,
)


fde_profile = FDEProfile(
    name="Sakshi",
    job_description=(
        "Responsible for understanding customer requirements, "
        "building AI-powered solutions, integrating APIs, "
        "troubleshooting issues and ensuring successful delivery."
    ),
    responsibilities=[
        "Understand customer requirements",
        "Develop and integrate AI solutions",
        "Investigate technical issues",
        "Coordinate with engineering and product teams",
        "Track customer commitments",
        "Maintain technical documentation",
    ],
    technical_skills=[
        "Python",
        "LangGraph",
        "REST APIs",
        "React",
        "LLM applications",
        "RAG",
    ],
    areas_of_ownership=[
        "Customer integrations",
        "AI workflows",
        "Technical delivery",
    ],
)


projects = [
    Project(
        project_id="P001",
        name="Customer AI Integration",
        customer_name="Customer A",
        business_priority=BusinessPriority.CRITICAL,
        delivery_date="2026-12-07",
    ),
    Project(
        project_id="P002",
        name="Knowledge Assistant",
        customer_name="Customer B",
        business_priority=BusinessPriority.HIGH,
        delivery_date="2026-12-10",
    ),
    Project(
        project_id="P003",
        name="Internal Agent Evaluation",
        customer_name="Internal",
        business_priority=BusinessPriority.MEDIUM,
        delivery_date="2026-12-15",
    ),
]


tasks = [
    Task(
        task_id="T001",
        title="Resolve API authentication issue",
        description="Investigate authentication failures in customer integration.",
        project_id="P001",
        status=TaskStatus.BLOCKED,
        business_priority=BusinessPriority.CRITICAL,
        customer_impact=CustomerImpact.HIGH,
        due_date="2026-12-04",
        estimated_effort_hours=3,
        dependencies=[
            Dependency(
                description="Waiting for updated API credentials",
                owner="Customer A",
            )
        ],
    ),
    Task(
        task_id="T002",
        title="Complete API integration testing",
        description="Run integration tests after authentication is resolved.",
        project_id="P001",
        status=TaskStatus.TODO,
        depends_on_task_ids=["T001"],
        business_priority=BusinessPriority.HIGH,
        customer_impact=CustomerImpact.HIGH,
        due_date="2026-12-05",
        estimated_effort_hours=4,
        dependencies=[
            Dependency(
                description="API authentication must be resolved",
                owner="Engineering",
            )
        ],
    ),
    Task(
        task_id="T003",
        title="Improve document retrieval",
        description="Improve retrieval quality for customer knowledge assistant.",
        project_id="P002",
        status=TaskStatus.IN_PROGRESS,
        business_priority=BusinessPriority.HIGH,
        customer_impact=CustomerImpact.MEDIUM,
        due_date="2026-12-08",
        estimated_effort_hours=5,
    ),
    Task(
        task_id="T004",
        title="Prepare agent evaluation report",
        description="Document evaluation results and identify failure cases.",
        project_id="P003",
        status=TaskStatus.TODO,
        business_priority=BusinessPriority.MEDIUM,
        customer_impact=CustomerImpact.LOW,
        due_date="2026-12-12",
        estimated_effort_hours=2,
    ),
]
