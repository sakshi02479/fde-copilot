from agents.task_agent import evaluate_tasks
from data.sample.demo_data import tasks, projects

results = evaluate_tasks(
    tasks=[
        task.model_dump(mode="json")
        for task in tasks
    ],
    projects=[
        project.model_dump(mode="json")
        for project in projects
    ],
)

for task in results:
    print(
        task["task_id"],
        task["due_date"],
        task["deadline_status"],
        task["days_until_due"],
    )