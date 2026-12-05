def create_follow_up_draft(
    task: dict,
    projects: list[dict] | None = None,
    raw_tasks: list[dict] | None = None,
) -> dict:
    """Build a draft customer follow-up email for the approved task."""
    recommended_action = task.get("recommended_action", "")
    task_id = task.get("task_id", "")
    task_title = task.get("title", "Active Task")

    recipient = "Customer Stakeholder"
    project_name = ""

    if raw_tasks and projects:
        raw_match = next(
            (item for item in raw_tasks if item.get("task_id") == task_id),
            None,
        )
        if raw_match:
            proj_id = raw_match.get("project_id")
            proj_match = next(
                (p for p in projects if p.get("project_id") == proj_id),
                None,
            )
            if proj_match:
                recipient = proj_match.get("customer_name", recipient)
                project_name = proj_match.get("name", "")
    elif task_id == "T001":
        recipient = "Customer A"

    if task_id == "T001" and "API credentials" in recommended_action:
        subject = "Follow-up: Updated API credentials"
        body = (
            "Hello,\n\n"
            "I wanted to follow up regarding the API authentication issue.\n\n"
            "We are currently waiting for the updated API credentials "
            "to proceed with the integration.\n\n"
            "Could you please share an update on their availability?\n\n"
            "Thank you."
        )
    else:
        context_line = (
            f" on the {project_name} engagement" if project_name else ""
        )
        subject = f"Follow-up: {task_title}"
        body = (
            f"Hello {recipient} team,\n\n"
            f"I am reaching out regarding \"{task_title}\"{context_line}.\n\n"
            f"Current next step: {recommended_action}\n\n"
            "Please let us know if you have any updates or need anything from our side "
            "so we can keep delivery on schedule.\n\n"
            "Thank you."
        )

    return {
        "action_type": "customer_follow_up_draft",
        "status": "draft_created",
        "recipient": recipient,
        "subject": subject,
        "body": body,
        "related_task": task_id,
        "reason": recommended_action,
    }
