
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt

from graph.state import FDEAgentState
from agents.task_agent import evaluate_tasks, generate_ai_briefing
from tools.action_tools import create_follow_up_draft
from rag.qa import FDEKnowledgeAssistant


def evaluate_tasks_node(state: FDEAgentState):
    scored_tasks = evaluate_tasks(
        tasks=state["tasks"],
        projects=state["projects"],
    )
    return {"scored_tasks": scored_tasks}



def generate_briefing_node(state: FDEAgentState):
    briefing = generate_ai_briefing(
        profile=state["profile"],
        scored_tasks=state["scored_tasks"],
        knowledge_answer=state["knowledge_answer"],
    )

    return {"daily_briefing": briefing}



def approval_node(state: FDEAgentState):
    actionable_tasks = [
        task for task in state["scored_tasks"]
        if task["is_actionable"]
    ]

    if not actionable_tasks:
        return {"approval_status": "no_action_required"}

    task = actionable_tasks[0]

    decision = interrupt({
        "message": "FDE Copilot wants your approval before proceeding.",
        "task": task["title"],
        "recommended_action": task["recommended_action"],
        "priority_score": task["priority_score"],
        "question": "Do you approve this recommendation?",
    })

    return {
        "approval_status": "approved" if decision else "rejected"
    }


def execute_action_node(state: FDEAgentState):
    if state["approval_status"] != "approved":
        return {
            "action_result": {
                "status": "skipped",
                "reason": "Human approval was not granted."
            }
        }

    actionable_tasks = [
        task for task in state["scored_tasks"]
        if task["is_actionable"]
    ]

    if not actionable_tasks:
        return {
            "action_result": {
                "status": "skipped",
                "reason": "No actionable tasks available to execute."
            }
        }

    task = actionable_tasks[0]

    draft = create_follow_up_draft(
        task,
        projects=state.get("projects"),
        raw_tasks=state.get("tasks"),
    )

    return {"action_result": draft}


def build_fde_workflow(checkpointer=None):
    workflow = StateGraph(FDEAgentState)

    workflow.add_node("evaluate_tasks", evaluate_tasks_node)
    workflow.add_node("generate_briefing", generate_briefing_node)
    workflow.add_node("approval", approval_node)
    workflow.add_node("execute_action", execute_action_node)
    workflow.add_node("retrieve_knowledge", retrieve_knowledge_node)

    workflow.add_edge(START, "evaluate_tasks")
    workflow.add_edge("evaluate_tasks", "retrieve_knowledge")
    workflow.add_edge("retrieve_knowledge", "generate_briefing")
    workflow.add_edge("generate_briefing", "approval")
    workflow.add_edge("approval", "execute_action")
    workflow.add_edge("execute_action", END)

    return workflow.compile(checkpointer=checkpointer)


def retrieve_knowledge_node(state: FDEAgentState):

    assistant = FDEKnowledgeAssistant()

    # Identify tasks that need unblocking
    blocked_tasks = [
        task for task in state["scored_tasks"]
        if (
            str(task.get("status", "")).lower() == "blocked"
            or "unblock" in str(
                task.get("recommended_action", "")
            ).lower()
        )
    ]

    # No blockers found
    if not blocked_tasks:
        return {
            "knowledge_answer": (
                "No blocked tasks currently require "
                "technical investigation."
            ),
            "knowledge_sources": [],
        }

    knowledge_results = []
    all_sources = set()

    # Retrieve knowledge separately for each blocker
    for task in blocked_tasks:

        question = f"""
        Investigate this FDE task using the available
        technical documentation.

        Task: {task.get('title', '')}

        Description: {task.get('description', '')}

        Current status: {task.get('status', '')}

        Recommended action: {
            task.get('recommended_action', '')
        }

        Identify:
        1. The technical root cause.
        2. What is blocking progress.
        3. The recommended next step.
        """

        result = assistant.ask(question)

        knowledge_results.append(
            f"""
            Task: {task.get('title', '')}

            Technical Investigation:
            {result['answer']}
            """
        )

        all_sources.update(result["sources"])

    return {
        "knowledge_answer": "\n\n".join(knowledge_results),
        "knowledge_sources": sorted(all_sources),
    }
