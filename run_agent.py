
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from graph.workflow import build_fde_workflow
from data.sample.demo_data import fde_profile, projects, tasks


def main():
    print("\nStarting FDE Copilot...\n")

    initial_state = {
        "profile": fde_profile.model_dump(mode="json"),
        "projects": [
            project.model_dump(mode="json")
            for project in projects
        ],
        "tasks": [
            task.model_dump(mode="json")
            for task in tasks
        ],
        "scored_tasks": [],
        "daily_briefing": "",
        "errors": [],
        "approval_status": "pending",
        "action_result": {},
        "knowledge_answer": "",
        "knowledge_sources": [],
    }

    # SQLite stores the workflow checkpoints.
    with SqliteSaver.from_conn_string(
        "fde_checkpoints.sqlite"
    ) as checkpointer:

        workflow = build_fde_workflow(checkpointer)

        config = {
            "configurable": {
                "thread_id": "fde-demo-session-001"
            }
        }

        result = workflow.invoke(initial_state, config)

        print("\n========== FDE TASK PRIORITIES ==========\n")

        for task in result["scored_tasks"]:
            print(f"Task: {task['title']}")
            print(f"ID: {task['task_id']}")
            print(f"Score: {task['priority_score']}/100")
            print(f"Action: {task['action_type']}")
            print(f"Recommended: {task['recommended_action']}")
            print(f"Actionable: {task['is_actionable']}")
            print("-" * 50)

        print("\n========== DAILY AI BRIEFING ==========\n")
        print(result["daily_briefing"])

        # Check whether LangGraph paused for approval.
        if "__interrupt__" in result:
            approval_details = result["__interrupt__"][0].value

            print("\n========== HUMAN APPROVAL REQUIRED ==========\n")
            print("Task:", approval_details["task"])
            print("Recommended action:", approval_details["recommended_action"])
            print("Priority:", approval_details["priority_score"])
            print("\n", approval_details["message"])

            answer = input(
                "\nApprove this recommendation? (yes/no): "
            ).strip().lower()

            approved = answer in ("yes", "y")

            # Resume the interrupted workflow.
            final_result = workflow.invoke(
                Command(resume=approved),
                config,
            )

            print("\n========== APPROVAL RESULT ==========\n")
            print("Status:", final_result["approval_status"])

            print("\n========== ACTION EXECUTION ==========\n")

            action = final_result["action_result"]

            print("Action status:", action["status"])

            if action["status"] == "draft_created":
                print("Recipient:", action["recipient"])
                print("Subject:", action["subject"])
                print("\nEmail draft:\n")
                print(action["body"])
            else:
                print("Action skipped:", action["reason"])

            if approved:
                print("Recommendation approved by human.")
            else:
                print("Recommendation rejected by human.")

        print("\nWorkflow execution completed.")


if __name__ == "__main__":
    main()
