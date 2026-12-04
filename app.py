
import streamlit as st

from data.sample.demo_data import fde_profile, tasks, projects
from agents.task_agent import evaluate_tasks
from rag.qa import FDEKnowledgeAssistant

from graph.workflow import build_fde_workflow
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

import uuid
import sqlite3

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="FDE Copilot",
    page_icon="🤖",
    layout="wide",
)


# --------------------------------------------------
# TASK INTELLIGENCE
# --------------------------------------------------

scored_tasks = evaluate_tasks(
    tasks=[
        task.model_dump(mode="json")
        for task in tasks
    ],
    projects=[
        project.model_dump(mode="json")
        for project in projects
    ],
)



@st.cache_resource
def get_workflow():

    # Keep the SQLite connection alive for the
    # lifetime of the Streamlit application.
    conn = sqlite3.connect(
        "fde_checkpoints.sqlite",
        check_same_thread=False,
    )

    checkpointer = SqliteSaver(conn)

    # Initialise checkpoint tables.
    checkpointer.setup()

    workflow = build_fde_workflow(checkpointer)

    return workflow

# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

with st.sidebar:
    st.title("🤖 FDE Copilot")
    st.caption("AI Productivity Assistant")

    st.divider()

    selected_page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "My Tasks",
            "Knowledge Assistant",
            "Action Centre",
        ],
    )


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

st.title("🤖 FDE Copilot")

st.caption(
    "Your AI-powered command centre for "
    "Forward Deployed Engineering"
)

st.divider()


if selected_page == "Dashboard":

    st.header("Daily Overview")

    total_tasks = len(tasks)

    blocked_tasks = sum(
        1 for task in tasks
        if task.status.value == "blocked"
    )

    pending_tasks = sum(
        1 for task in tasks
        if task.status.value in [
            "todo",
            "in_progress",
            "blocked",
        ]
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Tasks", total_tasks)

    with col2:
        st.metric("Active Blockers", blocked_tasks)

    with col3:
        st.metric("Pending Tasks", pending_tasks)
    scored_tasks = evaluate_tasks(
        tasks=[
            task.model_dump(mode="json")
            for task in tasks
        ],
        projects=[
            project.model_dump(mode="json")
            for project in projects
        ],
    )

    overdue_count = sum(
        task["deadline_status"] == "overdue"
        for task in scored_tasks
    )

    due_today_count = sum(
        task["deadline_status"] == "due_today"
        for task in scored_tasks
    )

    upcoming_count = sum(
        task["deadline_status"] == "upcoming"
        for task in scored_tasks
    )

    st.subheader("Deadline Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Overdue Tasks", overdue_count)
    col2.metric("Due Today", due_today_count)
    col3.metric("Upcoming Tasks", upcoming_count)

    st.divider()

    st.subheader("Active Projects")

    for project in projects:
        st.write(f"**{project.name}**")

        st.caption(
            f"Customer: {project.customer_name} | "
            f"Priority: {project.business_priority.value}"
        )

        st.divider()

    st.subheader("Welcome to FDE Copilot")

    st.write(
        """
        FDE Copilot helps you manage customer commitments,
        identify technical blockers, prioritise work, and
        recommend the next best actions.
        """
    )


# --------------------------------------------------
# MY TASKS
# --------------------------------------------------

elif selected_page == "My Tasks":

    st.header("My Tasks")

    st.caption(
        "AI-powered task prioritisation and recommendations"
    )

    st.divider()

    # Task summary
    actionable_count = sum(
        1 for task in scored_tasks
        if task["is_actionable"]
    )

    blocked_count = sum(
        1 for task in scored_tasks
        if not task["is_actionable"]
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Tasks", len(scored_tasks))

    with col2:
        st.metric("Actionable Tasks", actionable_count)

    with col3:
        st.metric("Waiting on Dependencies", blocked_count)

    st.divider()

    # Display prioritised tasks
    for task in scored_tasks:

        with st.container(border=True):

            col1, col2 = st.columns([4, 1])

            with col1:
                st.subheader(task["title"])
                st.caption(f"Task ID: {task['task_id']}")

            with col2:
                st.metric(
                    "AI Priority Score",
                    f"{task['priority_score']}/100",
                )

            st.write(
                f"**Status:** {task['status']}"
            )

            st.write(
                f"**Recommended Action:** "
                f"{task['recommended_action']}"
            )
            deadline_status = task.get(
                "deadline_status",
                "no_deadline"
            )

            days_until_due = task.get("days_until_due")

            deadline_labels = {
                "overdue": "🔴 Overdue",
                "due_today": "🟠 Due Today",
                "upcoming": "🔵 Upcoming",
                "on_track": "🟢 On Track",
                "no_deadline": "⚪ No Deadline",
            }

            deadline_label = deadline_labels.get(
                deadline_status,
                "⚪ No Deadline"
            )

            if days_until_due is not None:
                if days_until_due < 0:
                    deadline_text = (
                        f"{deadline_label} "
                        f"({abs(days_until_due)} days overdue)"
                    )
                elif days_until_due == 0:
                    deadline_text = deadline_label
                else:
                    deadline_text = (
                        f"{deadline_label} "
                        f"({days_until_due} days remaining)"
                    )
            else:
                deadline_text = deadline_label

            st.write(f"**Deadline:** {deadline_text}")

            if task["is_actionable"]:
                st.success("Ready to take action")
            else:
                st.warning("Waiting for dependencies")

            if task.get("due_date"):
                st.write(f"**Due Date:** {task['due_date']}")

            if task.get("ai_reasoning"):
                st.caption(task["ai_reasoning"])


# --------------------------------------------------
# KNOWLEDGE ASSISTANT
# --------------------------------------------------


elif selected_page == "Knowledge Assistant":

    st.header("Knowledge Assistant")

    st.caption(
        "Ask questions about your customer documentation "
        "and technical knowledge."
    )

    st.divider()

    question = st.text_input(
        "Ask a technical question",
        placeholder="Why is Customer A's API integration blocked?",
    )

    if st.button("Ask FDE Copilot", type="primary"):

        if not question.strip():
            st.warning("Please enter a question.")

        else:
            try:
                with st.spinner(
                    "Searching documentation and generating an answer..."
                ):
                    assistant = FDEKnowledgeAssistant()
                    result = assistant.ask(question)

                st.subheader("Answer")
                st.markdown(result["answer"])

                st.divider()

                st.subheader("Reference Documents")

                for source in result["sources"]:
                    st.write(f"📄 {source}")

            except Exception as error:
                st.error(
                    f"Unable to answer your question: {error}"
                )


# --------------------------------------------------
# ACTION CENTRE
# --------------------------------------------------


elif selected_page == "Action Centre":

    st.header("Action Centre")

    st.caption(
        "Review AI recommendations and approve actions "
        "before execution."
    )

    st.divider()

    # Initialise session state
    if "pending_approval" not in st.session_state:
        st.session_state.pending_approval = None

    if "action_result" not in st.session_state:
        st.session_state.action_result = None

    # Start workflow
    if st.session_state.pending_approval is None:

        st.write(
            "Run FDE Copilot to analyse your tasks, "
            "retrieve technical knowledge, and recommend "
            "the next best action."
        )

        if st.button("Run FDE Copilot", type="primary"):

            try:
                with st.spinner(
                    "Analysing tasks and generating recommendations..."
                ):

                    workflow = get_workflow()

                    thread_id = str(uuid.uuid4())

                    config = {
                        "configurable": {
                            "thread_id": thread_id
                        }
                    }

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
                        "knowledge_answer": "",
                        "knowledge_sources": [],
                        "daily_briefing": "",
                        "errors": [],
                        "approval_status": "pending",
                        "action_result": {},
                    }

                    result = workflow.invoke(
                        initial_state,
                        config
                    )

                if "__interrupt__" in result:

                    approval_details = result[
                        "__interrupt__"
                    ][0].value

                    st.session_state.pending_approval = {
                        "thread_id": thread_id,
                        "config": config,
                        "details": approval_details,
                        "briefing": result.get(
                            "daily_briefing", ""
                        ),
                    }

                    st.rerun()

                else:
                    st.session_state.action_result = result.get(
                        "action_result", {}
                    )

                    st.rerun()

            except Exception as error:
                st.error(f"Workflow failed: {error}")

    # Display pending approval
    if st.session_state.pending_approval:

        pending = st.session_state.pending_approval
        details = pending["details"]

        st.subheader("Approval Required")

        st.warning(
            "FDE Copilot recommends the following action. "
            "Please review it before proceeding."
        )

        if pending["briefing"]:
            with st.expander("View AI Daily Briefing"):
                st.markdown(pending["briefing"])

        st.markdown(f"**Task:** {details['task']}")

        st.markdown(
            f"**Recommended action:** "
            f"{details['recommended_action']}"
        )

        st.metric(
            "Priority Score",
            details["priority_score"]
        )

        st.write(details["message"])

        col1, col2 = st.columns(2)

        with col1:
            approve = st.button(
                "Approve",
                type="primary",
                use_container_width=True
            )

        with col2:
            reject = st.button(
                "Reject",
                use_container_width=True
            )

        if approve or reject:

            try:
                workflow = get_workflow()

                with st.spinner("Processing your decision..."):

                    result = workflow.invoke(
                        Command(resume=approve),
                        pending["config"]
                    )

                st.session_state.action_result = result.get(
                    "action_result", {}
                )

                st.session_state.pending_approval = None

                st.rerun()

            except Exception as error:
                st.error(f"Unable to process decision: {error}")

    # Display execution result
    if st.session_state.action_result:

        result = st.session_state.action_result

        st.divider()
        st.subheader("Action Execution Result")

        if result.get("status") == "draft_created":

            st.success("Follow-up email draft created!")

            st.write(
                f"**Recipient:** {result.get('recipient')}"
            )

            st.write(
                f"**Subject:** {result.get('subject')}"
            )

            st.text_area(
                "Email Draft",
                value=result.get("body", ""),
                height=220,
            )

            st.info(
                "This is a draft only. No email has been sent."
            )

        elif result.get("status") == "skipped":

            st.warning(
                result.get("reason", "Action was not executed.")
            )

        if st.button("Start New Workflow"):

            st.session_state.action_result = None
            st.rerun()
