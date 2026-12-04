
from datetime import date
from typing import Any

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from database.models import (
    BusinessPriority,
    CustomerImpact,
    Task,
    TaskStatus,
)

import os
from datetime import date


load_dotenv()


PRIORITY_SCORE = {
    BusinessPriority.CRITICAL: 30,
    BusinessPriority.HIGH: 20,
    BusinessPriority.MEDIUM: 10,
    BusinessPriority.LOW: 5,
}

IMPACT_SCORE = {
    CustomerImpact.HIGH: 25,
    CustomerImpact.MEDIUM: 15,
    CustomerImpact.LOW: 5,
}


def calculate_urgency(due_date: date | None) -> int:
    """Calculate urgency based on the task deadline."""

    if due_date is None:
        return 0

    days_remaining = (due_date - date.today()).days

    if days_remaining < 0:
        return 30
    elif days_remaining == 0:
        return 28
    elif days_remaining <= 2:
        return 22
    elif days_remaining <= 7:
        return 15
    elif days_remaining <= 14:
        return 8

    return 3

def classify_deadline(due_date):
    """
    Classify a task deadline relative to today's date.
    """
    if not due_date:
        return {
            "deadline_status": "no_deadline",
            "days_until_due": None,
        }

    today = date.today()

    if due_date < today:
        status = "overdue"
    elif due_date == today:
        status = "due_today"
    elif (due_date - today).days <= 3:
        status = "upcoming"
    else:
        status = "on_track"

    return {
        "deadline_status": status,
        "days_until_due": (due_date - today).days,
    }


def evaluate_tasks(
    tasks: list[dict[str, Any]],
    projects: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Deterministically evaluate tasks before sending
    their context to Gemini.
    """

    validated_tasks = [
        Task.model_validate(task) for task in tasks
    ]

    task_statuses = {
        task.task_id: task.status
        for task in validated_tasks
    }

    results = []

    for task in validated_tasks:

        if task.status == TaskStatus.COMPLETED:
            continue

        priority = PRIORITY_SCORE[task.business_priority]
        impact = IMPACT_SCORE[task.customer_impact]
        urgency = calculate_urgency(task.due_date)
        deadline_info = classify_deadline(task.due_date)

        # Identify tasks that depend on this task.
        downstream_count = sum(
            task.task_id in other.depends_on_task_ids
            for other in validated_tasks
        )

        dependency_bonus = min(downstream_count * 5, 10)

        score = min(
            priority + impact + urgency + dependency_bonus,
            100,
        )

        # Identify unresolved task dependencies.
        unresolved_task_dependencies = [
            dependency_id
            for dependency_id in task.depends_on_task_ids
            if task_statuses.get(dependency_id)
            != TaskStatus.COMPLETED
        ]

        is_waiting = bool(unresolved_task_dependencies)

        if is_waiting:
            action_type = "wait_for_dependency"
            actionable = False

            recommended_action = (
                "Wait for the prerequisite task(s): "
                + ", ".join(unresolved_task_dependencies)
            )

        elif task.status == TaskStatus.BLOCKED:
            action_type = "unblock"
            actionable = True

            unresolved_external = [
                dependency
                for dependency in task.dependencies
                if not dependency.is_resolved
            ]

            if unresolved_external:
                dependency = unresolved_external[0]

                recommended_action = (
                    f"Follow up with {dependency.owner} "
                    f"regarding: {dependency.description}"
                )
            else:
                recommended_action = (
                    "Investigate and resolve the blocker."
                )

        else:
            action_type = "execute"
            actionable = True

            recommended_action = (
                f"Continue working on: {task.title}"
            )

        results.append({
            "task_id": task.task_id,
            "title": task.title,
            "status": task.status.value,
            # Preserve the original task deadline
            "due_date": (
                task.due_date.isoformat()
                if task.due_date
                else None
            ),
            "deadline_status": deadline_info["deadline_status"],
            "days_until_due": deadline_info["days_until_due"],
            "priority_score": score,
            "action_type": action_type,
            "is_actionable": actionable,
            "recommended_action": recommended_action,
            "priority_reasons": {
                "business_priority": priority,
                "customer_impact": impact,
                "deadline_urgency": urgency,
                "downstream_dependency": dependency_bonus,
            },
            "waiting_for": unresolved_task_dependencies,
        })

    # Executable actions come before tasks that are waiting.
    results.sort(
        key=lambda item: (
            item["is_actionable"],
            item["priority_score"],
        ),
        reverse=True,
    )

    return results



def generate_ai_briefing(
    profile,
    scored_tasks,
    knowledge_answer=""
):
    import os
    import traceback
    from dotenv import load_dotenv
    from langchain_google_genai import ChatGoogleGenerativeAI

    load_dotenv()

    try:
        llm = ChatGoogleGenerativeAI(
            model=os.getenv(
                "GEMINI_MODEL",
                "gemini-3.5-flash-lite"
            ),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            max_retries=2,
            timeout=60,
            max_output_tokens=1000,
        )

        # Prepare task details
        task_details = []

        for task in scored_tasks:
            task_details.append(
                f"""
Task ID: {task.get('task_id')}
Title: {task.get('title')}
Description: {task.get('description', '')}
Status: {task.get('status')}
Priority Score: {task.get('priority_score')}
Due Date: {task.get('due_date') or 'Not specified'}
Recommended Action: {task.get('recommended_action', 'None')}
Reasoning: {task.get('ai_reasoning', 'Not available')}
Actionable: {task.get('is_actionable')}
"""
            )

        tasks_context = "\n".join(task_details)

        # Prepare explicit deadline information
        deadline_summary = []

        for task in scored_tasks:
            due_date = task.get("due_date")

            if due_date:
                deadline_summary.append(
                    f"{task.get('task_id')} - "
                    f"{task.get('title')}: Due on {due_date}"
                )

        deadline_context = (
            "\n".join(deadline_summary)
            if deadline_summary
            else "No task due dates are available."
        )

        # Generate briefing
        prompt = f"""
You are an intelligent FDE Copilot assistant.

Prepare a concise and actionable daily briefing
for the Forward Deployed Engineer.

FDE PROFILE:
Name: {profile.get('name', 'FDE')}
Role: {profile.get('role', 'Forward Deployed Engineer')}
Responsibilities: {profile.get('responsibilities', [])}

TASK DETAILS:
{tasks_context}

TECHNICAL INVESTIGATION FROM KNOWLEDGE BASE:
{knowledge_answer or 'No additional technical investigation available.'}

IMPORTANT DEADLINE INFORMATION:
{deadline_context}

INSTRUCTIONS:

1. Identify the most important tasks based on their priority scores.

2. Explain the critical blockers and their root causes
   using the supplied technical investigation.

3. Recommend clear next actions to unblock work.

4. Explain task dependencies.
   Identify tasks that cannot proceed until another task is completed.

5. Include all available task due dates in the
   Important Upcoming Deadlines section.

6. Never claim that no deadlines are available when
   the deadline information above contains dates.

7. Do not invent, modify, or assume any dates.

8. Distinguish between blocked, in-progress, todo,
   and completed tasks.

9. Do not recommend executing a non-actionable task
   before its dependencies are resolved.

10. Keep the briefing concise, structured, and actionable.

Use exactly these sections:

### 1. Most Important Tasks to Focus on Today

### 2. Critical Blockers and Their Root Causes

### 3. Recommended Next Actions to Unblock Work

### 4. Dependencies That Need Attention

### 5. Important Upcoming Deadlines

Return only the daily briefing.
"""

        response = llm.invoke(prompt)

        answer = response.content

        if isinstance(answer, list):
            answer = "\n".join(
                item["text"]
                for item in answer
                if isinstance(item, dict)
                and "text" in item
            )

        return answer

    except Exception as e:
        print("\n========== GEMINI API ERROR ==========")
        print(f"Error: {e}")
        traceback.print_exc()
        print("======================================\n")

        return (
            "AI explanation is temporarily unavailable. "
            "The deterministic task prioritisation "
            "results are still available."
        )
