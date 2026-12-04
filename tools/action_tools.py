def create_follow_up_draft(task):
    dependency = task["recommended_action"]

    return {
        "action_type": "customer_follow_up_draft",
        "status": "draft_created",
        "recipient": "Customer A",
        "subject": "Follow-up: Updated API credentials",
        "body": f"""
Hello,

I wanted to follow up regarding the API authentication issue.

We are currently waiting for the updated API credentials
to proceed with the integration.

Could you please share an update on their availability?

Thank you.
        """.strip(),
        "related_task": task["task_id"],
        "reason": dependency,
    }