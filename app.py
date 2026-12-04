import html
import sqlite3
import uuid

import streamlit as st
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from agents.task_agent import evaluate_tasks
from data.sample.demo_data import fde_profile, projects, tasks
from graph.workflow import build_fde_workflow
from rag.qa import FDEKnowledgeAssistant


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="FDE Copilot · AI Command Centre",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# STYLING & UI HELPERS
# --------------------------------------------------


def inject_custom_styles() -> None:
    """Apply clean, modern styling for the FDE Copilot command centre."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1220px;
        }
        .hero-banner {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 55%, #312E81 100%);
            color: #F8FAFC;
            padding: 1.65rem 1.65rem;
            border-radius: 14px;
            margin-bottom: 1.25rem;
            border: 1px solid rgba(148, 163, 184, 0.22);
            box-shadow: 0 6px 20px rgba(15, 23, 42, 0.08);
        }
        .hero-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.75rem;
        }
        .hero-title {
            font-size: 1.55rem;
            font-weight: 700;
            margin: 0;
            letter-spacing: -0.02em;
            color: #FFFFFF;
        }
        .hero-subtitle {
            font-size: 0.92rem;
            color: #CBD5E1;
            margin-top: 0.35rem;
            margin-bottom: 0;
        }
        .hero-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            padding: 0.35rem 0.75rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            background: rgba(255, 255, 255, 0.12);
            color: #F8FAFC;
            border: 1px solid rgba(255, 255, 255, 0.18);
        }
        .hero-pill-alert {
            background: rgba(239, 68, 68, 0.22);
            border-color: rgba(248, 113, 113, 0.5);
            color: #FEE2E2;
        }
        .badge {
            display: inline-block;
            padding: 0.18rem 0.58rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.01em;
            line-height: 1.4;
            margin-right: 0.3rem;
            margin-bottom: 0.2rem;
        }
        .badge-critical { background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5; }
        .badge-high { background: #FEF3C7; color: #92400E; border: 1px solid #FCD34D; }
        .badge-medium { background: #E0E7FF; color: #3730A3; border: 1px solid #A5B4FC; }
        .badge-low { background: #F1F5F9; color: #475569; border: 1px solid #CBD5E1; }
        .badge-blocked { background: #FEE2E2; color: #B91C1C; border: 1px solid #FECACA; }
        .badge-in_progress { background: #DBEAFE; color: #1D4ED8; border: 1px solid #BFDBFE; }
        .badge-todo { background: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; }
        .badge-completed { background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; }
        .badge-actionable { background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; }
        .badge-waiting { background: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }
        .badge-source { background: #EEF2FF; color: #4338CA; border: 1px solid #C7D2FE; }
        .badge-skill { background: #F1F5F9; color: #1E293B; border: 1px solid #E2E8F0; }
        .focus-label {
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #4F46E5;
            margin-bottom: 0.35rem;
        }
        .focus-heading {
            font-size: 1.02rem;
            font-weight: 600;
            color: #0F172A;
            margin-bottom: 0.35rem;
        }
        .focus-body {
            font-size: 0.88rem;
            color: #475569;
            margin: 0;
            line-height: 1.45;
        }
        .workflow-bar {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin: 0.5rem 0 1.15rem 0;
        }
        .step-pill {
            padding: 0.38rem 0.78rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            border: 1px solid #E2E8F0;
            background: #FFFFFF;
            color: #64748B;
        }
        .step-active {
            background: #EEF2FF;
            color: #4338CA;
            border-color: #818CF8;
        }
        .step-done {
            background: #ECFDF5;
            color: #047857;
            border-color: #6EE7B7;
        }
        .sidebar-card {
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 0.85rem;
            margin-bottom: 0.75rem;
        }
        .sidebar-name {
            font-weight: 700;
            font-size: 0.96rem;
            color: #0F172A;
            margin-bottom: 0.15rem;
        }
        .sidebar-role {
            font-size: 0.8rem;
            color: #475569;
            margin-bottom: 0.55rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_badge(label: str, variant: str) -> str:
    """Return an HTML pill badge with escaped text."""
    safe_label = html.escape(label)
    safe_variant = html.escape(variant)
    return f'<span class="badge badge-{safe_variant}">{safe_label}</span>'


def format_status_label(status: str) -> str:
    """Convert internal snake_case status values into readable labels."""
    return {
        "todo": "To Do",
        "in_progress": "In Progress",
        "blocked": "Blocked",
        "completed": "Completed",
    }.get(status, status.replace("_", " ").title())


def format_deadline_text(
    deadline_status: str,
    days_until_due: int | None,
) -> tuple[str, str]:
    """Return a readable deadline string and badge style variant."""
    labels = {
        "overdue": ("🔴 Overdue", "critical"),
        "due_today": ("🟠 Due Today", "high"),
        "upcoming": ("🔵 Upcoming", "medium"),
        "on_track": ("🟢 On Track", "actionable"),
        "no_deadline": ("⚪ No Deadline", "low"),
    }
    base_label, variant = labels.get(
        deadline_status,
        ("⚪ No Deadline", "low"),
    )

    if days_until_due is None:
        return base_label, variant
    if days_until_due < 0:
        return f"{base_label} ({abs(days_until_due)}d overdue)", variant
    if days_until_due == 0:
        return base_label, variant
    return f"{base_label} ({days_until_due}d left)", variant


def build_lookup_maps() -> tuple[dict, dict]:
    """Build quick lookup maps for projects and task models."""
    project_by_id = {project.project_id: project for project in projects}
    task_by_id = {task.task_id: task for task in tasks}
    return project_by_id, task_by_id


# --------------------------------------------------
# BACKEND INITIALISATION
# --------------------------------------------------


@st.cache_resource
def get_workflow():
    """Initialise the SQLite-checkpointed LangGraph workflow once."""
    conn = sqlite3.connect(
        "fde_checkpoints.sqlite",
        check_same_thread=False,
    )
    checkpointer = SqliteSaver(conn)
    checkpointer.setup()
    return build_fde_workflow(checkpointer)


def get_scored_tasks() -> list[dict]:
    """Evaluate and rank tasks deterministically."""
    return evaluate_tasks(
        tasks=[task.model_dump(mode="json") for task in tasks],
        projects=[project.model_dump(mode="json") for project in projects],
    )


# --------------------------------------------------
# SHARED CHROME (SIDEBAR & HEADER)
# --------------------------------------------------

NAV_OPTIONS = {
    "Dashboard": "📊 Dashboard",
    "My Tasks": "✅ My Tasks",
    "Knowledge Assistant": "🧠 Knowledge Assistant",
    "Action Centre": "⚡ Action Centre",
}


def render_sidebar(scored_tasks: list[dict]) -> str:
    """Render sidebar navigation, FDE profile, and live workspace pulse."""
    blocked_count = sum(1 for t in tasks if t.status.value == "blocked")
    urgent_count = sum(
        1
        for t in scored_tasks
        if t["deadline_status"] in ("overdue", "due_today")
    )

    with st.sidebar:
        st.markdown("## 🤖 FDE Copilot")
        st.caption("Intelligent Productivity Command Centre")
        st.divider()

        selected_key = st.radio(
            "Workspace",
            options=list(NAV_OPTIONS.keys()),
            format_func=lambda key: NAV_OPTIONS[key],
            label_visibility="collapsed",
        )

        st.divider()

        skills_html = "".join(
            format_badge(skill, "skill")
            for skill in fde_profile.technical_skills[:4]
        )
        st.markdown(
            f"""
            <div class="sidebar-card">
                <div class="sidebar-name">👤 {html.escape(fde_profile.name)}</div>
                <div class="sidebar-role">{html.escape(fde_profile.role)}</div>
                <div>{skills_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2 = st.columns(2)
        col1.metric("Blockers", blocked_count)
        col2.metric("Due/Overdue", urgent_count)

        st.caption("Mode: Synthetic Demo · Draft-Only Actions")

    return selected_key


def render_hero_banner(scored_tasks: list[dict]) -> None:
    """Render the top command-centre banner with live status pills."""
    blocked_count = sum(1 for t in tasks if t.status.value == "blocked")
    actionable_count = sum(1 for t in scored_tasks if t["is_actionable"])

    blocker_pill_cls = (
        "hero-pill hero-pill-alert" if blocked_count > 0 else "hero-pill"
    )
    blocker_text = (
        f"⚠ {blocked_count} Active Blocker"
        if blocked_count == 1
        else f"⚠ {blocked_count} Active Blockers"
    )

    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-top">
                <div>
                    <p class="hero-title">🤖 FDE Copilot Command Centre</p>
                    <p class="hero-subtitle">
                        Prioritise customer commitments, diagnose technical blockers, and approve next actions.
                    </p>
                </div>
                <div>
                    <span class="{blocker_pill_cls}">{html.escape(blocker_text)}</span>
                    <span class="hero-pill">⚡ {actionable_count} Actionable</span>
                    <span class="hero-pill">📁 {len(projects)} Projects</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------
# PAGE 1: INTELLIGENT DASHBOARD
# --------------------------------------------------


def render_dashboard(
    scored_tasks: list[dict],
    project_by_id: dict,
    task_by_id: dict,
) -> None:
    """Render the executive FDE dashboard aligned with README capabilities."""
    st.subheader("Daily Overview")

    total_tasks = len(tasks)
    blocked_tasks = [t for t in tasks if t.status.value == "blocked"]
    actionable_tasks = [t for t in scored_tasks if t["is_actionable"]]
    overdue_or_today = sum(
        1
        for t in scored_tasks
        if t["deadline_status"] in ("overdue", "due_today")
    )
    upcoming_count = sum(
        1 for t in scored_tasks if t["deadline_status"] == "upcoming"
    )

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    with kpi1:
        with st.container(border=True):
            st.metric("Active Tasks", total_tasks)
    with kpi2:
        with st.container(border=True):
            st.metric("Active Blockers", len(blocked_tasks))
    with kpi3:
        with st.container(border=True):
            st.metric(
                "Overdue / Due Today",
                overdue_or_today,
                delta=f"{upcoming_count} upcoming" if upcoming_count else None,
                delta_color="off",
            )
    with kpi4:
        with st.container(border=True):
            st.metric("Actionable Now", len(actionable_tasks))

    # Answer the 3 core FDE questions highlighted in the README
    st.subheader("Today's Command Brief")
    top_task = actionable_tasks[0] if actionable_tasks else (scored_tasks[0] if scored_tasks else None)
    primary_blocker = blocked_tasks[0] if blocked_tasks else None

    q1, q2, q3 = st.columns(3)

    with q1:
        with st.container(border=True):
            if top_task:
                top_model = task_by_id.get(top_task["task_id"])
                top_proj = project_by_id.get(top_model.project_id) if top_model else None
                proj_line = (
                    f"{top_proj.customer_name} · {top_proj.name}"
                    if top_proj
                    else "Active Engagement"
                )
                st.markdown(
                    f"""
                    <div class="focus-label">1. What should I focus on today?</div>
                    <div class="focus-heading">{html.escape(top_task['title'])}</div>
                    <p class="focus-body">
                        Priority Score: <strong>{top_task['priority_score']}/100</strong><br/>
                        {html.escape(proj_line)}
                    </p>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.info("All tasks are completed.")

    with q2:
        with st.container(border=True):
            if primary_blocker:
                dep_text = (
                    f"{primary_blocker.dependencies[0].owner}: "
                    f"{primary_blocker.dependencies[0].description}"
                    if primary_blocker.dependencies
                    else "External dependency unresolved."
                )
                st.markdown(
                    f"""
                    <div class="focus-label">2. What is blocking my progress?</div>
                    <div class="focus-heading">{html.escape(primary_blocker.title)}</div>
                    <p class="focus-body">{html.escape(dep_text)}</p>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    """
                    <div class="focus-label">2. What is blocking my progress?</div>
                    <div class="focus-heading">No active blockers</div>
                    <p class="focus-body">All engagements are currently unblocked.</p>
                    """,
                    unsafe_allow_html=True,
                )

    with q3:
        with st.container(border=True):
            next_action = (
                top_task["recommended_action"]
                if top_task
                else "Review upcoming project milestones."
            )
            st.markdown(
                f"""
                <div class="focus-label">3. What action should I take next?</div>
                <div class="focus-heading">{html.escape(next_action)}</div>
                <p class="focus-body">
                    Open <strong>Knowledge Assistant</strong> for technical root cause or
                    <strong>Action Centre</strong> to generate an approved follow-up draft.
                </p>
                """,
                unsafe_allow_html=True,
            )

    st.divider()

    # Active Projects Grid
    st.subheader("Active Customer Projects")
    project_cols = st.columns(len(projects))
    for col, project in zip(project_cols, projects):
        project_tasks = [t for t in tasks if t.project_id == project.project_id]
        proj_blocked = sum(1 for t in project_tasks if t.status.value == "blocked")
        prio_val = project.business_priority.value
        delivery_str = (
            project.delivery_date.isoformat() if project.delivery_date else "TBD"
        )
        with col:
            with st.container(border=True):
                badges = format_badge(prio_val.upper(), prio_val)
                if proj_blocked:
                    badges += format_badge(f"{proj_blocked} Blocked", "blocked")
                st.markdown(badges, unsafe_allow_html=True)
                st.markdown(f"**{project.name}**")
                st.caption(f"Customer: {project.customer_name}")
                st.caption(
                    f"Target Delivery: {delivery_str} · {len(project_tasks)} task(s)"
                )

    st.divider()

    # Priority Queue Preview
    st.subheader("Priority Queue & Deadlines")
    for item in scored_tasks:
        task_model = task_by_id.get(item["task_id"])
        proj = project_by_id.get(task_model.project_id) if task_model else None
        deadline_text, deadline_variant = format_deadline_text(
            item.get("deadline_status", "no_deadline"),
            item.get("days_until_due"),
        )
        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 2, 1.4])
            with c1:
                customer_tag = f"{proj.customer_name} · " if proj else ""
                st.markdown(f"**{item['task_id']} — {item['title']}**")
                st.caption(f"{customer_tag}{item['recommended_action']}")
            with c2:
                status_badge = format_badge(
                    format_status_label(item["status"]),
                    item["status"],
                )
                deadline_badge = format_badge(deadline_text, deadline_variant)
                st.markdown(
                    f"{status_badge}{deadline_badge}",
                    unsafe_allow_html=True,
                )
            with c3:
                st.markdown(f"**{item['priority_score']}/100**")
                st.progress(item["priority_score"] / 100)


# --------------------------------------------------
# PAGE 2: MY TASKS
# --------------------------------------------------


def render_my_tasks(
    scored_tasks: list[dict],
    project_by_id: dict,
    task_by_id: dict,
) -> None:
    """Render prioritised tasks with explainable scoring and dependencies."""
    st.subheader("AI-Powered Task Prioritisation")
    st.caption(
        "Tasks are scored by business priority, customer impact, deadline urgency, "
        "and downstream dependency impact."
    )

    actionable_count = sum(1 for t in scored_tasks if t["is_actionable"])
    blocked_count = sum(1 for t in scored_tasks if t["status"] == "blocked")
    waiting_count = sum(1 for t in scored_tasks if not t["is_actionable"])

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Active", len(scored_tasks))
    m2.metric("Actionable Now", actionable_count)
    m3.metric("Blocked", blocked_count)
    m4.metric("Waiting on Dependencies", waiting_count)

    st.divider()

    # Interactive Filters
    f1, f2 = st.columns([2, 2])
    with f1:
        status_filter = st.selectbox(
            "Filter by Readiness",
            [
                "All Tasks",
                "Actionable Only",
                "Blocked",
                "Waiting on Dependencies",
            ],
        )
    with f2:
        project_options = ["All Projects"] + [
            f"{p.customer_name} — {p.name}" for p in projects
        ]
        project_filter = st.selectbox("Filter by Project", project_options)

    filtered_tasks = []
    for item in scored_tasks:
        if status_filter == "Actionable Only" and not item["is_actionable"]:
            continue
        if status_filter == "Blocked" and item["status"] != "blocked":
            continue
        if status_filter == "Waiting on Dependencies" and item["is_actionable"]:
            continue

        task_model = task_by_id.get(item["task_id"])
        proj = project_by_id.get(task_model.project_id) if task_model else None
        if project_filter != "All Projects" and proj:
            if f"{proj.customer_name} — {proj.name}" != project_filter:
                continue

        filtered_tasks.append((item, task_model, proj))

    if not filtered_tasks:
        st.info("No tasks match the selected filters.")
        return

    for item, task_model, proj in filtered_tasks:
        deadline_text, deadline_variant = format_deadline_text(
            item.get("deadline_status", "no_deadline"),
            item.get("days_until_due"),
        )
        with st.container(border=True):
            top_left, top_right = st.columns([4.2, 1.3])

            with top_left:
                badges = (
                    format_badge(item["task_id"], "source")
                    + format_badge(
                        format_status_label(item["status"]),
                        item["status"],
                    )
                    + format_badge(deadline_text, deadline_variant)
                    + (
                        format_badge("Ready to Execute", "actionable")
                        if item["is_actionable"]
                        else format_badge("Waiting on Dependency", "waiting")
                    )
                )
                st.markdown(badges, unsafe_allow_html=True)
                st.markdown(f"### {item['title']}")

                meta_parts = []
                if proj:
                    meta_parts.append(f"**Project:** {proj.name} ({proj.customer_name})")
                if task_model:
                    meta_parts.append(
                        f"**Effort:** {task_model.estimated_effort_hours:g}h"
                    )
                if item.get("due_date"):
                    meta_parts.append(f"**Due:** {item['due_date']}")
                if meta_parts:
                    st.caption("  ·  ".join(meta_parts))

                if task_model and task_model.description:
                    st.write(task_model.description)

            with top_right:
                st.metric("Priority Score", f"{item['priority_score']}/100")
                st.progress(item["priority_score"] / 100)

            if item["status"] == "blocked":
                st.error(f"**Recommended Action:** {item['recommended_action']}")
            elif item["is_actionable"]:
                st.success(f"**Recommended Action:** {item['recommended_action']}")
            else:
                st.warning(f"**Recommended Action:** {item['recommended_action']}")

            # Dependencies & Explainable Priority Breakdown
            with st.expander("Explainable Priority Breakdown & Dependencies"):
                reasons = item.get("priority_reasons", {})
                r1, r2, r3, r4 = st.columns(4)
                r1.metric("Business Priority", f"+{reasons.get('business_priority', 0)}")
                r2.metric("Customer Impact", f"+{reasons.get('customer_impact', 0)}")
                r3.metric("Deadline Urgency", f"+{reasons.get('deadline_urgency', 0)}")
                r4.metric(
                    "Downstream Impact",
                    f"+{reasons.get('downstream_dependency', 0)}",
                )

                if item.get("waiting_for"):
                    st.write(
                        f"**Blocked by prerequisite task(s):** "
                        f"{', '.join(item['waiting_for'])}"
                    )
                if task_model and task_model.dependencies:
                    for dep in task_model.dependencies:
                        status_tag = "Resolved" if dep.is_resolved else "Pending"
                        st.write(
                            f"- **External Dependency ({dep.owner} · {status_tag}):** "
                            f"{dep.description}"
                        )
                if item.get("ai_reasoning"):
                    st.caption(item["ai_reasoning"])


# --------------------------------------------------
# PAGE 3: KNOWLEDGE ASSISTANT (RAG)
# --------------------------------------------------

SUGGESTED_QUESTIONS = [
    "Why is Customer A's API integration blocked?",
    "What are the integration prerequisites for Customer A?",
    "What is the recommended next step for Customer A?",
]


def ask_knowledge_assistant(question: str) -> None:
    """Query the RAG assistant and append the result to session history."""
    st.session_state.rag_history.append({"role": "user", "content": question})
    try:
        with st.spinner("Searching ChromaDB vector store and synthesising answer..."):
            assistant = FDEKnowledgeAssistant()
            result = assistant.ask(question)
        st.session_state.rag_history.append(
            {
                "role": "assistant",
                "content": result["answer"],
                "sources": result.get("sources", []),
                "error": False,
            }
        )
    except Exception as error:
        st.session_state.rag_history.append(
            {
                "role": "assistant",
                "content": f"Unable to answer your question: {error}",
                "sources": [],
                "error": True,
            }
        )


def render_knowledge_assistant() -> None:
    """Render the RAG Knowledge Assistant with quick prompts and source citations."""
    st.subheader("Technical Knowledge Assistant (RAG)")
    st.caption(
        "Ask questions grounded in your uploaded customer technical documentation."
    )

    badges = (
        format_badge("ChromaDB Vector Retrieval", "source")
        + format_badge("Gemini Grounded Q&A", "medium")
        + format_badge("Source Citations", "actionable")
    )
    st.markdown(badges, unsafe_allow_html=True)

    if "rag_history" not in st.session_state:
        st.session_state.rag_history = []

    st.markdown("**Try a quick question:**")
    q_cols = st.columns(len(SUGGESTED_QUESTIONS))
    for idx, (col, prompt_text) in enumerate(zip(q_cols, SUGGESTED_QUESTIONS)):
        with col:
            if st.button(
                prompt_text,
                key=f"suggested_q_{idx}",
                use_container_width=True,
            ):
                ask_knowledge_assistant(prompt_text)
                st.rerun()

    if st.session_state.rag_history:
        _, clear_col = st.columns([5, 1])
        with clear_col:
            if st.button("Clear Chat", use_container_width=True):
                st.session_state.rag_history = []
                st.rerun()

    st.divider()

    if not st.session_state.rag_history:
        with st.container(border=True):
            st.markdown(
                "Ask a question below or pick a quick prompt above to search "
                "indexed technical documents (such as `customer_a_api.txt`)."
            )

    for entry in st.session_state.rag_history:
        with st.chat_message(entry["role"]):
            if entry.get("error"):
                st.error(entry["content"])
            else:
                st.markdown(entry["content"])
                sources = entry.get("sources") or []
                if sources:
                    source_badges = "".join(
                        format_badge(f"📄 {src}", "source") for src in sources
                    )
                    st.markdown(
                        f"**Reference Documents:** {source_badges}",
                        unsafe_allow_html=True,
                    )

    user_question = st.chat_input(
        "Ask a technical question (e.g., Why is Customer A's API integration blocked?)"
    )
    if user_question and user_question.strip():
        ask_knowledge_assistant(user_question.strip())
        st.rerun()


# --------------------------------------------------
# PAGE 4: ACTION CENTRE & DAILY BRIEFING (HITL)
# --------------------------------------------------


def render_workflow_stepper(stage: str) -> None:
    """Display the 5-stage LangGraph human-in-the-loop workflow progress."""
    steps = [
        "1. Prioritise Tasks",
        "2. Retrieve Knowledge",
        "3. AI Daily Briefing",
        "4. Human Approval",
        "5. Follow-up Draft",
    ]
    if stage == "idle":
        done_until, active_idx = -1, 0
    elif stage == "pending_approval":
        done_until, active_idx = 2, 3
    else:
        done_until, active_idx = 4, -1

    pills = []
    for idx, label in enumerate(steps):
        if idx <= done_until:
            cls = "step-pill step-done"
        elif idx == active_idx:
            cls = "step-pill step-active"
        else:
            cls = "step-pill"
        pills.append(f'<span class="{cls}">{html.escape(label)}</span>')

    st.markdown(
        f'<div class="workflow-bar">{"".join(pills)}</div>',
        unsafe_allow_html=True,
    )


def render_action_centre() -> None:
    """Render the LangGraph HITL Action Centre and AI Daily Briefing."""
    st.subheader("AI Daily Briefing & Human-in-the-Loop Action Centre")
    st.caption(
        "Orchestrated via LangGraph with SQLite checkpointing. "
        "All recommended customer communications require explicit human approval."
    )

    if "pending_approval" not in st.session_state:
        st.session_state.pending_approval = None
    if "action_result" not in st.session_state:
        st.session_state.action_result = None
    if "last_briefing" not in st.session_state:
        st.session_state.last_briefing = ""
    if "last_sources" not in st.session_state:
        st.session_state.last_sources = []

    if st.session_state.pending_approval:
        stage = "pending_approval"
    elif st.session_state.action_result:
        stage = "completed"
    else:
        stage = "idle"

    render_workflow_stepper(stage)

    # Stage 1: Launch workflow
    if stage == "idle":
        with st.container(border=True):
            st.markdown("#### Ready to Run Autonomous FDE Workflow")
            st.write(
                "FDE Copilot will evaluate your task priorities, investigate "
                "blockers in ChromaDB, generate an executive AI Daily Briefing, "
                "and pause for your approval before drafting any follow-up email."
            )
            if st.button("🚀 Run FDE Copilot", type="primary"):
                try:
                    with st.spinner(
                        "Evaluating tasks, retrieving knowledge, and generating AI Daily Briefing..."
                    ):
                        workflow = get_workflow()
                        thread_id = str(uuid.uuid4())
                        config = {"configurable": {"thread_id": thread_id}}
                        initial_state = {
                            "profile": fde_profile.model_dump(mode="json"),
                            "projects": [
                                project.model_dump(mode="json")
                                for project in projects
                            ],
                            "tasks": [
                                task.model_dump(mode="json") for task in tasks
                            ],
                            "scored_tasks": [],
                            "knowledge_answer": "",
                            "knowledge_sources": [],
                            "daily_briefing": "",
                            "errors": [],
                            "approval_status": "pending",
                            "action_result": {},
                        }
                        result = workflow.invoke(initial_state, config)

                    st.session_state.last_briefing = result.get(
                        "daily_briefing", ""
                    )
                    st.session_state.last_sources = result.get(
                        "knowledge_sources", []
                    )

                    if "__interrupt__" in result:
                        approval_details = result["__interrupt__"][0].value
                        st.session_state.pending_approval = {
                            "thread_id": thread_id,
                            "config": config,
                            "details": approval_details,
                            "briefing": st.session_state.last_briefing,
                            "sources": st.session_state.last_sources,
                        }
                    else:
                        st.session_state.action_result = result.get(
                            "action_result", {}
                        )
                    st.rerun()
                except Exception as error:
                    st.error(f"Workflow failed: {error}")

    # Stage 2: Human Approval Interrupt + Prominent AI Daily Briefing
    if st.session_state.pending_approval:
        pending = st.session_state.pending_approval
        details = pending["details"]

        left_col, right_col = st.columns([1.35, 1])

        with left_col:
            with st.container(border=True):
                st.markdown("#### 📋 AI Daily Briefing")
                if pending.get("briefing"):
                    st.markdown(pending["briefing"])
                else:
                    st.info("Daily briefing was not generated.")
                sources = pending.get("sources") or []
                if sources:
                    source_badges = "".join(
                        format_badge(f"📄 {src}", "source") for src in sources
                    )
                    st.markdown(
                        f"**Grounded Sources:** {source_badges}",
                        unsafe_allow_html=True,
                    )

        with right_col:
            with st.container(border=True):
                st.markdown("#### ⏸ Approval Required")
                st.warning(
                    "Human-in-the-Loop checkpoint reached. "
                    "Review the recommended action before proceeding."
                )
                st.metric("Priority Score", f"{details['priority_score']}/100")
                st.markdown(f"**Target Task:** {details['task']}")
                st.markdown(
                    f"**Recommended Action:** {details['recommended_action']}"
                )
                st.caption(details["message"])

                b1, b2 = st.columns(2)
                with b1:
                    approve = st.button(
                        "✅ Approve & Draft",
                        type="primary",
                        use_container_width=True,
                    )
                with b2:
                    reject = st.button(
                        "✖ Reject",
                        use_container_width=True,
                    )

                if approve or reject:
                    try:
                        workflow = get_workflow()
                        with st.spinner("Resuming workflow checkpoint..."):
                            result = workflow.invoke(
                                Command(resume=approve),
                                pending["config"],
                            )
                        st.session_state.action_result = result.get(
                            "action_result", {}
                        )
                        st.session_state.pending_approval = None
                        st.rerun()
                    except Exception as error:
                        st.error(f"Unable to process decision: {error}")

    # Stage 3: Action Execution Result
    if st.session_state.action_result:
        result = st.session_state.action_result

        if st.session_state.last_briefing:
            with st.expander("📋 View AI Daily Briefing", expanded=False):
                st.markdown(st.session_state.last_briefing)

        with st.container(border=True):
            st.markdown("#### Action Execution Result")

            if result.get("status") == "draft_created":
                st.success(
                    "Follow-up email draft generated after human approval."
                )
                meta1, meta2 = st.columns(2)
                meta1.markdown(f"**To:** {result.get('recipient', 'N/A')}")
                meta2.markdown(f"**Subject:** {result.get('subject', 'N/A')}")

                st.text_area(
                    "Email Draft (Editable Preview)",
                    value=result.get("body", ""),
                    height=220,
                )
                st.info(
                    "Draft only — FDE Copilot does not send emails automatically."
                )

            elif result.get("status") == "skipped":
                st.warning(
                    result.get("reason", "Action was not executed.")
                )

            if st.button("🔄 Start New Workflow"):
                st.session_state.action_result = None
                st.session_state.last_briefing = ""
                st.session_state.last_sources = []
                st.rerun()


# --------------------------------------------------
# MAIN APPLICATION ENTRYPOINT
# --------------------------------------------------


def main() -> None:
    inject_custom_styles()
    project_by_id, task_by_id = build_lookup_maps()
    scored_tasks = get_scored_tasks()

    selected_page = render_sidebar(scored_tasks)
    render_hero_banner(scored_tasks)

    if selected_page == "Dashboard":
        render_dashboard(scored_tasks, project_by_id, task_by_id)
    elif selected_page == "My Tasks":
        render_my_tasks(scored_tasks, project_by_id, task_by_id)
    elif selected_page == "Knowledge Assistant":
        render_knowledge_assistant()
    elif selected_page == "Action Centre":
        render_action_centre()


if __name__ == "__main__":
    main()
