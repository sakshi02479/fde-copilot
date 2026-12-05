from datetime import date
import html
from pathlib import Path
import sqlite3
import uuid

import streamlit as st
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from agents.task_agent import evaluate_tasks
from database.models import (
    BusinessPriority,
    CustomerImpact,
    Dependency,
    FDEProfile,
    Project,
    Task,
    TaskStatus,
)
from database.store import WorkspaceStore
from graph.workflow import build_fde_workflow
from rag.qa import FDEKnowledgeAssistant
from rag.retriever import FDERetriever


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
    """Apply a cohesive, equal-height design system across sidebar and pages."""
    st.markdown(
        """
        <style>
        /* Layout & Typography */
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
            max-width: 1200px;
        }
        h2, h3 {
            letter-spacing: -0.015em;
        }

        /* Sleek Dark-Slate Sidebar */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0B1120 0%, #0F172A 65%, #131C31 100%);
            border-right: 1px solid rgba(148, 163, 184, 0.14);
        }
        [data-testid="stSidebar"] [data-testid="stSidebarHeader"] button {
            color: #CBD5E1;
        }
        [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
            padding-top: 1.2rem;
        }
        [data-testid="stSidebar"] .stButton > button {
            justify-content: flex-start !important;
            text-align: left !important;
            border-radius: 10px;
            padding: 0.55rem 0.85rem;
            font-weight: 500;
            font-size: 0.9rem;
            transition: all 0.15s ease;
        }
        [data-testid="stSidebar"] .stButton > button > div {
            width: 100%;
            display: flex;
            justify-content: flex-start;
        }
        [data-testid="stSidebar"] .stButton > button p {
            text-align: left;
            margin: 0;
        }
        [data-testid="stSidebar"] .stButton > button[kind="secondary"] {
            background: transparent;
            color: #CBD5E1;
            border: 1px solid transparent;
        }
        [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
            background: rgba(255, 255, 255, 0.06);
            color: #FFFFFF;
            border-color: rgba(148, 163, 184, 0.18);
        }
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background: linear-gradient(90deg, #4F46E5 0%, #6366F1 100%);
            color: #FFFFFF;
            border: 1px solid rgba(165, 180, 252, 0.35);
            font-weight: 600;
            box-shadow: 0 4px 12px rgba(79, 70, 229, 0.32);
        }
        [data-testid="stSidebar"] [data-testid="stPopover"] > button {
            background: rgba(255, 255, 255, 0.05);
            color: #E2E8F0;
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 10px;
            font-size: 0.85rem;
            font-weight: 500;
        }
        [data-testid="stSidebar"] [data-testid="stPopover"] > button:hover {
            background: rgba(255, 255, 255, 0.1);
            border-color: rgba(165, 180, 252, 0.45);
            color: #FFFFFF;
        }

        .sb-brand {
            display: flex;
            align-items: center;
            gap: 0.7rem;
            padding: 0.25rem 0.15rem 0.9rem 0.15rem;
            margin-bottom: 0.6rem;
            border-bottom: 1px solid rgba(148, 163, 184, 0.14);
        }
        .sb-logo {
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.15rem;
            box-shadow: 0 4px 12px rgba(79, 70, 229, 0.35);
            flex-shrink: 0;
        }
        .sb-title {
            color: #F8FAFC;
            font-weight: 700;
            font-size: 1.05rem;
            line-height: 1.2;
            margin: 0;
        }
        .sb-sub {
            color: #94A3B8;
            font-size: 0.75rem;
            margin: 0.12rem 0 0 0;
        }
        .sb-nav-label {
            color: #64748B;
            font-size: 0.7rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            padding: 0.2rem 0.3rem 0.35rem 0.3rem;
        }
        .sb-pulse {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.55rem;
            margin: 0.85rem 0;
        }
        .sb-pulse-box {
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid rgba(148, 163, 184, 0.14);
            border-radius: 10px;
            padding: 0.65rem 0.7rem;
        }
        .sb-pulse-val {
            color: #F8FAFC;
            font-size: 1.25rem;
            font-weight: 700;
            line-height: 1.1;
        }
        .sb-pulse-val-alert {
            color: #FCA5A5;
        }
        .sb-pulse-lbl {
            color: #94A3B8;
            font-size: 0.7rem;
            margin-top: 0.2rem;
        }
        .sb-profile {
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid rgba(148, 163, 184, 0.14);
            border-radius: 12px;
            padding: 0.85rem;
            margin-bottom: 0.75rem;
        }
        .sb-profile-top {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            margin-bottom: 0.6rem;
        }
        .sb-avatar {
            width: 34px;
            height: 34px;
            border-radius: 999px;
            background: rgba(99, 102, 241, 0.25);
            border: 1px solid rgba(129, 140, 248, 0.45);
            color: #E0E7FF;
            font-weight: 700;
            font-size: 0.88rem;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }
        .sb-name {
            color: #F8FAFC;
            font-weight: 600;
            font-size: 0.9rem;
            line-height: 1.2;
        }
        .sb-role {
            color: #94A3B8;
            font-size: 0.74rem;
            margin-top: 0.1rem;
        }
        .sb-skill {
            display: inline-block;
            background: rgba(148, 163, 184, 0.12);
            color: #CBD5E1;
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 999px;
            padding: 0.14rem 0.5rem;
            font-size: 0.68rem;
            font-weight: 500;
            margin: 0.15rem 0.2rem 0 0;
        }
        .sb-footer {
            color: #64748B;
            font-size: 0.72rem;
            text-align: center;
            margin-top: 0.65rem;
        }

        /* Hero Banner */
        .hero-banner {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 55%, #312E81 100%);
            color: #F8FAFC;
            padding: 1.2rem 1.5rem;
            border-radius: 14px;
            margin-bottom: 1.35rem;
            border: 1px solid rgba(148, 163, 184, 0.2);
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
        }
        .hero-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.75rem;
            padding-top: 27px;
        }
        .hero-title {
            font-size: 1.42rem;
            font-weight: 700;
            margin: 0;
            letter-spacing: -0.02em;
            color: #FFFFFF;
        }
        .hero-subtitle {
            font-size: 0.88rem;
            color: #CBD5E1;
            margin: 0.28rem 0 0 0;
        }
        .hero-pills {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
        }
        .hero-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.32rem 0.72rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            background: rgba(255, 255, 255, 0.1);
            color: #F8FAFC;
            border: 1px solid rgba(255, 255, 255, 0.18);
        }
        .hero-pill-alert {
            background: rgba(239, 68, 68, 0.24);
            border-color: rgba(248, 113, 113, 0.55);
            color: #FEE2E2;
        }

        /* Uniform Equal-Height Card Grids */
        .grid-4 {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.9rem;
            margin-bottom: 1.4rem;
            align-items: stretch;
        }
        .grid-3 {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.95rem;
            margin-bottom: 1.4rem;
            align-items: stretch;
        }
        @media (max-width: 980px) {
            .grid-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
            .grid-3 { grid-template-columns: repeat(1, minmax(0, 1fr)); }
        }

        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 1rem 1.15rem;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        .kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        .kpi-value {
            font-size: 1.85rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0.35rem 0 0.2rem 0;
            line-height: 1.1;
        }
        .kpi-value-alert { color: #DC2626; }
        .kpi-sub {
            font-size: 0.78rem;
            color: #64748B;
        }

        .ui-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 1.05rem 1.15rem;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        .ui-card-accent {
            border-top: 3px solid #4F46E5;
        }
        .ui-card-alert {
            border-top: 3px solid #EF4444;
        }
        .ui-card-success {
            border-top: 3px solid #10B981;
        }
        .focus-label {
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #4F46E5;
            margin-bottom: 0.4rem;
        }
        .focus-label-alert { color: #DC2626; }
        .focus-label-success { color: #059669; }
        .focus-heading {
            font-size: 0.98rem;
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 0.4rem;
            line-height: 1.35;
        }
        .focus-body {
            font-size: 0.84rem;
            color: #475569;
            margin: 0;
            line-height: 1.45;
        }
        .card-footer-meta {
            margin-top: 0.85rem;
            padding-top: 0.65rem;
            border-top: 1px solid #F1F5F9;
            font-size: 0.78rem;
            color: #64748B;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.5rem;
        }

        /* Section Titles */
        .section-heading {
            font-size: 1.05rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0.25rem 0 0.75rem 0;
        }

        /* Priority Queue Uniform List */
        .queue-list {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        .queue-row {
            display: grid;
            grid-template-columns: 3.2fr 1.8fr 1.2fr;
            gap: 1rem;
            align-items: center;
            padding: 0.85rem 1.15rem;
            border-bottom: 1px solid #F1F5F9;
        }
        .queue-row:last-child {
            border-bottom: none;
        }
        .queue-title {
            font-weight: 600;
            font-size: 0.92rem;
            color: #0F172A;
        }
        .queue-sub {
            font-size: 0.8rem;
            color: #64748B;
            margin-top: 0.15rem;
        }
        .score-wrap {
            display: flex;
            flex-direction: column;
            gap: 0.3rem;
        }
        .score-text {
            font-size: 0.82rem;
            font-weight: 700;
            color: #0F172A;
            text-align: right;
        }
        .score-track {
            width: 100%;
            height: 6px;
            background: #E2E8F0;
            border-radius: 999px;
            overflow: hidden;
        }
        .score-fill {
            height: 100%;
            background: linear-gradient(90deg, #4F46E5, #6366F1);
            border-radius: 999px;
        }

        /* Badges */
        .badge {
            display: inline-block;
            padding: 0.16rem 0.56rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.01em;
            line-height: 1.45;
            margin-right: 0.3rem;
            margin-bottom: 0.15rem;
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

        /* Left-Accented Recommendation Callout inside Task Cards */
        .action-callout {
            padding: 0.65rem 0.9rem;
            border-radius: 8px;
            font-size: 0.86rem;
            margin: 0.5rem 0 0.75rem 0;
            border-left: 3px solid #4F46E5;
            background: #F8FAFC;
            color: #1E293B;
        }
        .action-callout-blocked {
            border-left-color: #EF4444;
            background: #FEF2F2;
            color: #7F1D1D;
        }
        .action-callout-ready {
            border-left-color: #10B981;
            background: #ECFDF5;
            color: #064E3B;
        }
        .action-callout-waiting {
            border-left-color: #F59E0B;
            background: #FFFBEB;
            color: #78350F;
        }

        /* Equal-Width Workflow Stepper */
        .workflow-bar {
            display: grid;
            grid-template-columns: repeat(5, minmax(0, 1fr));
            gap: 0.5rem;
            margin: 0.5rem 0 1.2rem 0;
        }
        @media (max-width: 900px) {
            .workflow-bar { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        .step-pill {
            text-align: center;
            padding: 0.48rem 0.5rem;
            border-radius: 10px;
            font-size: 0.78rem;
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
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_html(markup: str) -> None:
    """Render HTML cleanly without Markdown indented-code-block parsing."""
    cleaned = "\n".join(
        line.strip() for line in markup.splitlines() if line.strip()
    )
    st.markdown(cleaned, unsafe_allow_html=True)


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


def build_lookup_maps(
    projects: list[Project],
    tasks: list[Task],
) -> tuple[dict[str, Project], dict[str, Task]]:
    """Build quick lookup maps for projects and task models."""
    project_by_id = {project.project_id: project for project in projects}
    task_by_id = {task.task_id: task for task in tasks}
    return project_by_id, task_by_id


# --------------------------------------------------
# BACKEND INITIALISATION
# --------------------------------------------------


@st.cache_resource
def get_store() -> WorkspaceStore:
    """Return the SQLite workspace store."""
    return WorkspaceStore()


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


@st.cache_resource
def get_retriever() -> FDERetriever:
    """Initialise the ChromaDB retriever once."""
    return FDERetriever()


def get_scored_tasks(
    tasks: list[Task],
    projects: list[Project],
) -> list[dict]:
    """Evaluate and rank tasks deterministically."""
    return evaluate_tasks(
        tasks=[task.model_dump(mode="json") for task in tasks],
        projects=[project.model_dump(mode="json") for project in projects],
    )


# --------------------------------------------------
# SHARED CHROME (SIDEBAR & HEADER)
# --------------------------------------------------

NAV_OPTIONS = {
    "Dashboard": "📊  Dashboard",
    "My Tasks": "✅  My Tasks",
    "Knowledge Assistant": "🧠  Knowledge Assistant",
    "Action Centre": "⚡  Action Centre",
}

DOC_TYPES = [
    "runbook",
    "architecture",
    "troubleshooting",
    "meeting_notes",
    "checklist",
    "general",
]


def render_sidebar(
    store: WorkspaceStore,
    profile: FDEProfile,
    projects: list[Project],
    tasks: list[Task],
    scored_tasks: list[dict],
) -> str:
    """Render sleek dark-slate navigation, live pulse, and profile controls."""
    if "active_page" not in st.session_state:
        st.session_state.active_page = "Dashboard"

    blocked_count = sum(1 for t in tasks if t.status == TaskStatus.BLOCKED)
    urgent_count = sum(
        1
        for t in scored_tasks
        if t["deadline_status"] in ("overdue", "due_today")
    )
    initials = (profile.name[:1] or "F").upper()

    with st.sidebar:
        render_html(
            """
            <div class="sb-brand">
                <div class="sb-logo">🤖</div>
                <div>
                    <p class="sb-title">FDE Copilot</p>
                    <p class="sb-sub">Engineering Command</p>
                </div>
            </div>
            <div class="sb-nav-label">Workspace</div>
            """
        )

        for key, label in NAV_OPTIONS.items():
            is_active = st.session_state.active_page == key
            if st.button(
                label,
                key=f"nav_{key}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state.active_page = key
                st.rerun()

        blocker_cls = (
            "sb-pulse-val sb-pulse-val-alert"
            if blocked_count > 0
            else "sb-pulse-val"
        )
        render_html(
            f"""
            <div class="sb-pulse">
                <div class="sb-pulse-box">
                    <div class="{blocker_cls}">{blocked_count}</div>
                    <div class="sb-pulse-lbl">Active Blockers</div>
                </div>
                <div class="sb-pulse-box">
                    <div class="sb-pulse-val">{urgent_count}</div>
                    <div class="sb-pulse-lbl">Due / Overdue</div>
                </div>
            </div>
            """
        )

        skills_html = "".join(
            f'<span class="sb-skill">{html.escape(skill)}</span>'
            for skill in profile.technical_skills[:4]
        )
        render_html(
            f"""
            <div class="sb-profile">
                <div class="sb-profile-top">
                    <div class="sb-avatar">{html.escape(initials)}</div>
                    <div>
                        <div class="sb-name">{html.escape(profile.name)}</div>
                        <div class="sb-role">{html.escape(profile.role)}</div>
                    </div>
                </div>
                <div>{skills_html}</div>
            </div>
            """
        )

        with st.popover("⚙️ Workspace Settings", use_container_width=True):
            st.markdown("**Engineer Profile**")
            with st.form("profile_form"):
                new_name = st.text_input("Engineer Name", value=profile.name)
                new_role = st.text_input("Role", value=profile.role)
                new_skills = st.text_input(
                    "Skills (comma-separated)",
                    value=", ".join(profile.technical_skills),
                )
                if st.form_submit_button("Save Profile", use_container_width=True):
                    updated_skills = [
                        s.strip() for s in new_skills.split(",") if s.strip()
                    ]
                    updated_profile = profile.model_copy(
                        update={
                            "name": new_name.strip() or profile.name,
                            "role": new_role.strip() or profile.role,
                            "technical_skills": updated_skills,
                        }
                    )
                    store.save_profile(updated_profile)
                    st.rerun()

            st.divider()
            if st.button("Reset to Demo Data", use_container_width=True):
                store.reset_to_demo_data()
                st.session_state.pending_approval = None
                st.session_state.action_result = None
                st.session_state.last_briefing = ""
                st.session_state.last_sources = []
                st.rerun()

        st.markdown(
            '<div class="sb-footer">SQLite Workspace · Draft-Only Actions</div>',
            unsafe_allow_html=True,
        )

    return st.session_state.active_page


def render_hero_banner(
    projects: list[Project],
    tasks: list[Task],
    scored_tasks: list[dict],
) -> None:
    """Render the top command-centre banner with live status pills."""
    blocked_count = sum(1 for t in tasks if t.status == TaskStatus.BLOCKED)
    actionable_count = sum(1 for t in scored_tasks if t["is_actionable"])

    blocker_pill_cls = (
        "hero-pill hero-pill-alert" if blocked_count > 0 else "hero-pill"
    )
    blocker_text = (
        f"⚠ {blocked_count} Active Blocker"
        if blocked_count == 1
        else f"⚠ {blocked_count} Active Blockers"
    )

    render_html(
        f"""
        <div class="hero-banner">
            <div class="hero-top">
                <div>
                    <p class="hero-title">FDE Copilot Command Centre</p>
                    <p class="hero-subtitle">
                        Prioritise customer commitments, diagnose technical blockers, and approve next actions.
                    </p>
                </div>
                <div class="hero-pills">
                    <span class="{blocker_pill_cls}">{html.escape(blocker_text)}</span>
                    <span class="hero-pill">⚡ {actionable_count} Actionable</span>
                    <span class="hero-pill">📁 {len(projects)} Projects</span>
                </div>
            </div>
        </div>
        """
    )


# --------------------------------------------------
# PAGE 1: INTELLIGENT DASHBOARD
# --------------------------------------------------


def render_dashboard(
    projects: list[Project],
    tasks: list[Task],
    scored_tasks: list[dict],
    project_by_id: dict[str, Project],
    task_by_id: dict[str, Task],
) -> None:
    """Render an equal-height executive FDE dashboard."""
    active_tasks = [t for t in tasks if t.status != TaskStatus.COMPLETED]
    completed_count = sum(1 for t in tasks if t.status == TaskStatus.COMPLETED)
    blocked_tasks = [t for t in tasks if t.status == TaskStatus.BLOCKED]
    actionable_tasks = [t for t in scored_tasks if t["is_actionable"]]
    waiting_count = sum(1 for t in scored_tasks if not t["is_actionable"])
    overdue_or_today = sum(
        1
        for t in scored_tasks
        if t["deadline_status"] in ("overdue", "due_today")
    )
    upcoming_count = sum(
        1 for t in scored_tasks if t["deadline_status"] == "upcoming"
    )

    st.markdown('<div class="section-heading">Daily Overview</div>', unsafe_allow_html=True)

    # 1. Equal-Height 4-Card KPI Strip
    blocker_val_cls = "kpi-value kpi-value-alert" if blocked_tasks else "kpi-value"
    render_html(
        f"""
        <div class="grid-4">
            <div class="kpi-card">
                <div class="kpi-label">Active Tasks</div>
                <div class="kpi-value">{len(active_tasks)}</div>
                <div class="kpi-sub">{completed_count} completed overall</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Active Blockers</div>
                <div class="{blocker_val_cls}">{len(blocked_tasks)}</div>
                <div class="kpi-sub">Needs customer or team unblock</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Overdue / Due Today</div>
                <div class="kpi-value">{overdue_or_today}</div>
                <div class="kpi-sub">{upcoming_count} upcoming within 3 days</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Actionable Now</div>
                <div class="kpi-value">{len(actionable_tasks)}</div>
                <div class="kpi-sub">{waiting_count} waiting on dependencies</div>
            </div>
        </div>
        """
    )

    # 2. Equal-Height 3-Card Today's Command Brief
    st.markdown(
        '<div class="section-heading">Today\'s Command Brief</div>',
        unsafe_allow_html=True,
    )
    top_task = (
        actionable_tasks[0]
        if actionable_tasks
        else (scored_tasks[0] if scored_tasks else None)
    )
    primary_blocker = blocked_tasks[0] if blocked_tasks else None

    if top_task:
        top_model = task_by_id.get(top_task["task_id"])
        top_proj = project_by_id.get(top_model.project_id) if top_model else None
        focus_title = html.escape(top_task["title"])
        focus_desc = html.escape(
            f"{top_proj.customer_name} · {top_proj.name}"
            if top_proj
            else "Active Customer Engagement"
        )
        focus_footer_left = f"Priority {top_task['priority_score']}/100"
        focus_footer_right = html.escape(top_task["task_id"])
    else:
        focus_title = "All tasks completed"
        focus_desc = "No active tasks require attention right now."
        focus_footer_left = "Queue clear"
        focus_footer_right = "—"

    if primary_blocker:
        dep_text = (
            f"{primary_blocker.dependencies[0].owner}: "
            f"{primary_blocker.dependencies[0].description}"
            if primary_blocker.dependencies
            else "External dependency unresolved."
        )
        blocker_title = html.escape(primary_blocker.title)
        blocker_desc = html.escape(dep_text)
        blocker_footer_left = html.escape(primary_blocker.task_id)
        blocker_footer_right = "Blocked"
    else:
        blocker_title = "No active blockers"
        blocker_desc = "All engagements are currently unblocked."
        blocker_footer_left = "Status"
        blocker_footer_right = "Clear"

    next_action = (
        top_task["recommended_action"]
        if top_task
        else "Review upcoming project milestones."
    )

    render_html(
        f"""
        <div class="grid-3">
            <div class="ui-card ui-card-accent">
                <div>
                    <div class="focus-label">01 · What should I focus on today?</div>
                    <div class="focus-heading">{focus_title}</div>
                    <p class="focus-body">{focus_desc}</p>
                </div>
                <div class="card-footer-meta">
                    <span>{focus_footer_left}</span>
                    <span>{focus_footer_right}</span>
                </div>
            </div>
            <div class="ui-card ui-card-alert">
                <div>
                    <div class="focus-label focus-label-alert">02 · What is blocking my progress?</div>
                    <div class="focus-heading">{blocker_title}</div>
                    <p class="focus-body">{blocker_desc}</p>
                </div>
                <div class="card-footer-meta">
                    <span>{blocker_footer_left}</span>
                    <span>{blocker_footer_right}</span>
                </div>
            </div>
            <div class="ui-card ui-card-success">
                <div>
                    <div class="focus-label focus-label-success">03 · What action should I take next?</div>
                    <div class="focus-heading">{html.escape(next_action)}</div>
                    <p class="focus-body">Diagnose in Knowledge Assistant or draft a follow-up in Action Centre.</p>
                </div>
                <div class="card-footer-meta">
                    <span>Human-Approved</span>
                    <span>Draft-Only</span>
                </div>
            </div>
        </div>
        """
    )

    # 3. Equal-Height Active Customer Projects Grid
    st.markdown(
        '<div class="section-heading">Active Customer Projects</div>',
        unsafe_allow_html=True,
    )
    if not projects:
        st.info("No projects yet. Add one in My Tasks.")
    else:
        project_cards_html = []
        for project in projects:
            project_tasks = [
                t for t in tasks if t.project_id == project.project_id
            ]
            proj_blocked = sum(
                1 for t in project_tasks if t.status == TaskStatus.BLOCKED
            )
            prio_val = project.business_priority.value
            delivery_str = (
                project.delivery_date.isoformat()
                if project.delivery_date
                else "TBD"
            )
            badges = format_badge(prio_val.upper(), prio_val)
            if proj_blocked:
                badges += format_badge(f"{proj_blocked} Blocked", "blocked")

            project_cards_html.append(
                f"""
                <div class="ui-card">
                    <div>
                        <div style="margin-bottom: 0.5rem;">{badges}</div>
                        <div class="focus-heading">{html.escape(project.name)}</div>
                        <p class="focus-body">Customer: {html.escape(project.customer_name)}</p>
                    </div>
                    <div class="card-footer-meta">
                        <span>Delivery: {html.escape(delivery_str)}</span>
                        <span>{len(project_tasks)} task(s)</span>
                    </div>
                </div>
                """
            )
        render_html(
            f'<div class="grid-3">{"".join(project_cards_html)}</div>'
        )

    # 4. Uniform Priority Queue & Deadlines Table/List
    st.markdown(
        '<div class="section-heading">Priority Queue & Deadlines</div>',
        unsafe_allow_html=True,
    )
    if not scored_tasks:
        st.info("No active tasks to prioritise.")
    else:
        rows_html = []
        for item in scored_tasks:
            task_model = task_by_id.get(item["task_id"])
            proj = project_by_id.get(task_model.project_id) if task_model else None
            customer_tag = f"{proj.customer_name} · " if proj else ""
            deadline_text, deadline_variant = format_deadline_text(
                item.get("deadline_status", "no_deadline"),
                item.get("days_until_due"),
            )
            status_badge = format_badge(
                format_status_label(item["status"]),
                item["status"],
            )
            deadline_badge = format_badge(deadline_text, deadline_variant)
            score = item["priority_score"]

            rows_html.append(
                f"""
                <div class="queue-row">
                    <div>
                        <div class="queue-title">{html.escape(item['task_id'])} — {html.escape(item['title'])}</div>
                        <div class="queue-sub">{html.escape(customer_tag + item['recommended_action'])}</div>
                    </div>
                    <div>{status_badge}{deadline_badge}</div>
                    <div class="score-wrap">
                        <div class="score-text">{score}/100</div>
                        <div class="score-track">
                            <div class="score-fill" style="width: {score}%;"></div>
                        </div>
                    </div>
                </div>
                """
            )
        render_html(
            f'<div class="queue-list">{"".join(rows_html)}</div>'
        )


# --------------------------------------------------
# PAGE 2: MY TASKS
# --------------------------------------------------


def render_task_and_project_creator(
    store: WorkspaceStore,
    projects: list[Project],
    tasks: list[Task],
) -> None:
    """Render collapsible forms to add new tasks or customer projects."""
    with st.expander("➕ Add Task or Project"):
        task_tab, project_tab = st.tabs(["New Task", "New Project"])

        with task_tab:
            if not projects:
                st.warning("Create a project first before adding tasks.")
            else:
                with st.form("create_task_form", clear_on_submit=True):
                    c1, c2 = st.columns([2, 1])
                    title = c1.text_input(
                        "Task Title",
                        placeholder="e.g., Configure OAuth token refresh for Customer C",
                    )
                    project_map = {
                        f"{p.customer_name} — {p.name} ({p.project_id})": p.project_id
                        for p in projects
                    }
                    selected_proj_label = c2.selectbox(
                        "Project",
                        options=list(project_map.keys()),
                    )

                    description = st.text_area(
                        "Description",
                        placeholder="Technical context, acceptance criteria, or scope...",
                        height=80,
                    )

                    p1, p2, p3, p4 = st.columns(4)
                    status_val = p1.selectbox(
                        "Initial Status",
                        options=[
                            TaskStatus.TODO.value,
                            TaskStatus.IN_PROGRESS.value,
                            TaskStatus.BLOCKED.value,
                        ],
                        format_func=format_status_label,
                    )
                    prio_val = p2.selectbox(
                        "Business Priority",
                        options=[p.value for p in BusinessPriority],
                        index=1,
                    )
                    impact_val = p3.selectbox(
                        "Customer Impact",
                        options=[i.value for i in CustomerImpact],
                        index=0,
                    )
                    effort_hours = p4.number_input(
                        "Effort (hrs)",
                        min_value=0.5,
                        max_value=100.0,
                        value=2.0,
                        step=0.5,
                    )

                    d1, d2 = st.columns(2)
                    has_due_date = d1.checkbox("Set Due Date", value=True)
                    due_date_val = d1.date_input(
                        "Due Date",
                        value=date.today(),
                        disabled=not has_due_date,
                    )
                    prereq_options = [
                        f"{t.task_id}: {t.title}"
                        for t in tasks
                        if t.status != TaskStatus.COMPLETED
                    ]
                    selected_prereqs = d2.multiselect(
                        "Depends on Task(s)",
                        options=prereq_options,
                    )

                    dep1, dep2 = st.columns(2)
                    ext_owner = dep1.text_input(
                        "External Blocker Owner (optional)",
                        placeholder="e.g., Customer A / Infra Team",
                    )
                    ext_desc = dep2.text_input(
                        "External Blocker Description (optional)",
                        placeholder="e.g., Waiting for VPN allowlist approval",
                    )

                    if st.form_submit_button("Create Task", type="primary"):
                        if not title.strip():
                            st.error("Please provide a task title.")
                        else:
                            deps = []
                            if ext_owner.strip() and ext_desc.strip():
                                deps.append(
                                    Dependency(
                                        owner=ext_owner.strip(),
                                        description=ext_desc.strip(),
                                    )
                                )
                            prereq_ids = [
                                item.split(":")[0] for item in selected_prereqs
                            ]
                            new_task = Task(
                                task_id=store.next_task_id(),
                                title=title.strip(),
                                description=description.strip()
                                or title.strip(),
                                project_id=project_map[selected_proj_label],
                                status=TaskStatus(status_val),
                                business_priority=BusinessPriority(prio_val),
                                customer_impact=CustomerImpact(impact_val),
                                due_date=due_date_val if has_due_date else None,
                                estimated_effort_hours=float(effort_hours),
                                dependencies=deps,
                                depends_on_task_ids=prereq_ids,
                            )
                            store.upsert_task(new_task)
                            st.success(f"Added task {new_task.task_id}.")
                            st.rerun()

        with project_tab:
            with st.form("create_project_form", clear_on_submit=True):
                pc1, pc2 = st.columns(2)
                proj_name = pc1.text_input(
                    "Project Name",
                    placeholder="e.g., Webhook Pipeline Rollout",
                )
                customer_name = pc2.text_input(
                    "Customer Name",
                    placeholder="e.g., Customer C",
                )
                pp1, pp2 = st.columns(2)
                proj_prio = pp1.selectbox(
                    "Project Priority",
                    options=[p.value for p in BusinessPriority],
                    index=1,
                )
                proj_delivery = pp2.date_input(
                    "Target Delivery Date",
                    value=date.today(),
                )
                if st.form_submit_button("Create Project", type="primary"):
                    if not proj_name.strip() or not customer_name.strip():
                        st.error(
                            "Please provide both project name and customer name."
                        )
                    else:
                        new_project = Project(
                            project_id=store.next_project_id(),
                            name=proj_name.strip(),
                            customer_name=customer_name.strip(),
                            business_priority=BusinessPriority(proj_prio),
                            delivery_date=proj_delivery,
                        )
                        store.upsert_project(new_project)
                        st.success(f"Added project {new_project.project_id}.")
                        st.rerun()


def render_my_tasks(
    store: WorkspaceStore,
    projects: list[Project],
    tasks: list[Task],
    scored_tasks: list[dict],
    project_by_id: dict[str, Project],
    task_by_id: dict[str, Task],
) -> None:
    """Render prioritised tasks, live status updates, and task creation."""
    st.markdown(
        '<div class="section-heading">AI-Powered Task Prioritisation</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Scored deterministically by business priority, customer impact, "
        "deadline urgency, and downstream dependency impact."
    )

    actionable_count = sum(1 for t in scored_tasks if t["is_actionable"])
    blocked_count = sum(1 for t in scored_tasks if t["status"] == "blocked")
    waiting_count = sum(1 for t in scored_tasks if not t["is_actionable"])

    render_html(
        f"""
        <div class="grid-4">
            <div class="kpi-card">
                <div class="kpi-label">Total Active</div>
                <div class="kpi-value">{len(scored_tasks)}</div>
                <div class="kpi-sub">Open tasks in queue</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Actionable Now</div>
                <div class="kpi-value">{actionable_count}</div>
                <div class="kpi-sub">Ready to execute</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Blocked</div>
                <div class="kpi-value">{blocked_count}</div>
                <div class="kpi-sub">Requires unblocking</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Waiting on Deps</div>
                <div class="kpi-value">{waiting_count}</div>
                <div class="kpi-sub">Prerequisite pending</div>
            </div>
        </div>
        """
    )

    render_task_and_project_creator(store, projects, tasks)

    # Interactive Filters
    f1, f2 = st.columns(2)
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
        st.info("No active tasks match the selected filters.")
    else:
        status_options = [s.value for s in TaskStatus]
        for item, task_model, proj in filtered_tasks:
            deadline_text, deadline_variant = format_deadline_text(
                item.get("deadline_status", "no_deadline"),
                item.get("days_until_due"),
            )
            with st.container(border=True):
                top_left, top_right = st.columns([4.4, 1.2], vertical_alignment="top")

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
                    st.markdown(f"#### {item['title']}")

                    meta_parts = []
                    if proj:
                        meta_parts.append(
                            f"{proj.name} ({proj.customer_name})"
                        )
                    if task_model:
                        meta_parts.append(
                            f"Effort: {task_model.estimated_effort_hours:g}h"
                        )
                    if item.get("due_date"):
                        meta_parts.append(f"Due: {item['due_date']}")
                    if meta_parts:
                        st.caption("  ·  ".join(meta_parts))

                    if task_model and task_model.description:
                        st.write(task_model.description)

                with top_right:
                    score = item["priority_score"]
                    render_html(
                        f"""
                        <div class="score-wrap" style="padding-top: 0.25rem;">
                            <div class="kpi-label" style="text-align:right;">Priority</div>
                            <div class="score-text" style="font-size:1.35rem;">{score}/100</div>
                            <div class="score-track">
                                <div class="score-fill" style="width: {score}%;"></div>
                            </div>
                        </div>
                        """
                    )

                if item["status"] == "blocked":
                    callout_cls = "action-callout action-callout-blocked"
                elif item["is_actionable"]:
                    callout_cls = "action-callout action-callout-ready"
                else:
                    callout_cls = "action-callout action-callout-waiting"

                st.markdown(
                    f'<div class="{callout_cls}"><strong>Recommended Action:</strong> '
                    f'{html.escape(item["recommended_action"])}</div>',
                    unsafe_allow_html=True,
                )

                act1, act2, act3 = st.columns(
                    [2.4, 1.1, 0.9],
                    vertical_alignment="center",
                )
                current_idx = status_options.index(item["status"])
                new_status = act1.selectbox(
                    "Status",
                    options=status_options,
                    index=current_idx,
                    format_func=format_status_label,
                    key=f"status_select_{item['task_id']}",
                    label_visibility="collapsed",
                )
                if act2.button(
                    "Update Status",
                    key=f"save_status_{item['task_id']}",
                    use_container_width=True,
                ):
                    if new_status != item["status"]:
                        store.update_task_status(
                            item["task_id"], TaskStatus(new_status)
                        )
                        st.rerun()
                if act3.button(
                    "Delete",
                    key=f"del_task_{item['task_id']}",
                    use_container_width=True,
                ):
                    store.delete_task(item["task_id"])
                    st.rerun()

                with st.expander("Explainable Priority Breakdown & Dependencies"):
                    reasons = item.get("priority_reasons", {})
                    r1, r2, r3, r4 = st.columns(4)
                    r1.metric(
                        "Business Priority",
                        f"+{reasons.get('business_priority', 0)}",
                    )
                    r2.metric(
                        "Customer Impact",
                        f"+{reasons.get('customer_impact', 0)}",
                    )
                    r3.metric(
                        "Deadline Urgency",
                        f"+{reasons.get('deadline_urgency', 0)}",
                    )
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
                            status_tag = (
                                "Resolved" if dep.is_resolved else "Pending"
                            )
                            st.write(
                                f"- **External Dependency ({dep.owner} · {status_tag}):** "
                                f"{dep.description}"
                            )
                    if item.get("ai_reasoning"):
                        st.caption(item["ai_reasoning"])

    completed_tasks = [t for t in tasks if t.status == TaskStatus.COMPLETED]
    if completed_tasks:
        with st.expander(f"Completed Tasks ({len(completed_tasks)})"):
            for comp in completed_tasks:
                c1, c2 = st.columns([4, 1], vertical_alignment="center")
                c1.write(f"**{comp.task_id}** — {comp.title}")
                if c2.button(
                    "Reopen",
                    key=f"reopen_{comp.task_id}",
                    use_container_width=True,
                ):
                    store.update_task_status(comp.task_id, TaskStatus.TODO)
                    st.rerun()


# --------------------------------------------------
# PAGE 3: KNOWLEDGE ASSISTANT (RAG)
# --------------------------------------------------

SUGGESTED_QUESTIONS = [
    ("API Blocker Root Cause", "Why is Customer A's API integration blocked?"),
    ("Integration Prerequisites", "What are the integration prerequisites for Customer A?"),
    ("Recommended Next Step", "What is the recommended next step for Customer A?"),
]


def ask_knowledge_assistant(
    question: str,
    customer_filter: str | None = None,
    doc_type_filter: str | None = None,
) -> None:
    """Query the RAG assistant and append the result to session history."""
    st.session_state.rag_history.append({"role": "user", "content": question})
    try:
        with st.spinner(
            "Searching ChromaDB vector store and synthesising answer..."
        ):
            assistant = FDEKnowledgeAssistant()
            result = assistant.ask(
                question,
                customer=customer_filter,
                doc_type=doc_type_filter,
            )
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


def render_knowledge_uploader(
    retriever: FDERetriever,
    projects: list[Project],
) -> list[dict]:
    """Render uploader and indexed-documents manager for .txt, .md, and .pdf files."""
    indexed_docs = retriever.vector_store.list_indexed_documents()

    with st.expander("📤 Upload & Manage Knowledge Documents (.txt, .md, .pdf)"):
        known_customers = sorted(
            {"General"}
            | {p.customer_name for p in projects}
            | {doc["customer"] for doc in indexed_docs if doc.get("customer")}
        )

        with st.form("upload_doc_form", clear_on_submit=True):
            uploaded_file = st.file_uploader(
                "Upload Technical Doc, Runbook, or Meeting Notes",
                type=["txt", "md", "markdown", "pdf"],
            )
            u1, u2, u3 = st.columns([1.4, 1.4, 1.2])
            selected_customer = u1.selectbox(
                "Customer Scope",
                options=known_customers + ["Custom..."],
            )
            custom_customer = u2.text_input(
                "Custom Customer (if selected)",
                placeholder="e.g., Acme Corp",
            )
            selected_doc_type = u3.selectbox(
                "Document Type",
                options=DOC_TYPES,
            )

            if st.form_submit_button("Index Document", type="primary"):
                if uploaded_file is None:
                    st.warning("Please select a .txt, .md, or .pdf file first.")
                else:
                    customer_label = (
                        custom_customer.strip()
                        if selected_customer == "Custom..."
                        and custom_customer.strip()
                        else (
                            "General"
                            if selected_customer == "Custom..."
                            else selected_customer
                        )
                    )
                    uploads_dir = Path("data/uploads")
                    uploads_dir.mkdir(parents=True, exist_ok=True)
                    safe_name = Path(uploaded_file.name).name
                    dest_path = uploads_dir / safe_name
                    dest_path.write_bytes(uploaded_file.getvalue())

                    chunk_count = retriever.ingest_file(
                        file_path=str(dest_path),
                        source=dest_path.stem,
                        customer=customer_label,
                        doc_type=selected_doc_type,
                    )
                    if chunk_count:
                        st.success(
                            f"Indexed `{safe_name}` ({chunk_count} chunks) "
                            f"for {customer_label}."
                        )
                        st.rerun()
                    else:
                        st.warning(
                            "No extractable text was found in the uploaded file."
                        )

        if indexed_docs:
            st.markdown("**Indexed Documents in ChromaDB**")
            for doc in indexed_docs:
                dc1, dc2, dc3 = st.columns(
                    [3, 2, 1], vertical_alignment="center"
                )
                dc1.write(f"📄 **{doc['source']}** ({doc['chunks']} chunks)")
                dc2.caption(
                    f"Customer: {doc['customer']} · Type: {doc['doc_type']}"
                )
                if dc3.button(
                    "Remove",
                    key=f"remove_doc_{doc['source']}",
                    use_container_width=True,
                ):
                    retriever.vector_store.delete_source(doc["source"])
                    st.rerun()
        else:
            st.info("No documents are currently indexed in ChromaDB.")

    return indexed_docs


def render_knowledge_assistant(projects: list[Project]) -> None:
    """Render the RAG Knowledge Assistant with scoping filters and uploads."""
    st.markdown(
        '<div class="section-heading">Technical Knowledge Assistant (RAG)</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Ask questions grounded in your uploaded customer runbooks, "
        "architecture docs, and meeting notes."
    )

    badges = (
        format_badge("ChromaDB Vector Retrieval", "source")
        + format_badge("TXT · MD · PDF", "medium")
        + format_badge("Metadata Scoped Citations", "actionable")
    )
    st.markdown(badges, unsafe_allow_html=True)

    if "rag_history" not in st.session_state:
        st.session_state.rag_history = []

    indexed_docs: list[dict] = []
    retriever_error: str | None = None
    try:
        retriever = get_retriever()
        indexed_docs = render_knowledge_uploader(retriever, projects)
    except Exception as error:
        retriever_error = str(error)
        st.info(
            f"Knowledge base indexing is unavailable until configured: {error}"
        )

    available_customers = ["All"] + sorted(
        {p.customer_name for p in projects}
        | {doc["customer"] for doc in indexed_docs if doc.get("customer")}
    )
    available_types = ["All"] + sorted(
        set(DOC_TYPES)
        | {doc["doc_type"] for doc in indexed_docs if doc.get("doc_type")}
    )

    sf1, sf2 = st.columns(2)
    customer_scope = sf1.selectbox(
        "Filter Retrieval by Customer",
        options=available_customers,
    )
    doc_type_scope = sf2.selectbox(
        "Filter Retrieval by Document Type",
        options=available_types,
    )
    active_customer = None if customer_scope == "All" else customer_scope
    active_doc_type = None if doc_type_scope == "All" else doc_type_scope

    st.markdown("**Quick Prompts**")
    q_cols = st.columns(len(SUGGESTED_QUESTIONS))
    for idx, (col, (short_label, prompt_text)) in enumerate(
        zip(q_cols, SUGGESTED_QUESTIONS)
    ):
        with col:
            if st.button(
                f"✨ {short_label}",
                key=f"suggested_q_{idx}",
                help=prompt_text,
                use_container_width=True,
                disabled=bool(retriever_error),
            ):
                ask_knowledge_assistant(
                    prompt_text,
                    customer_filter=active_customer,
                    doc_type_filter=active_doc_type,
                )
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
                "Ask a question below, click a quick prompt above, or upload your own "
                "`.txt`, `.md`, or `.pdf` customer/product docs in the uploader above."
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
        ask_knowledge_assistant(
            user_question.strip(),
            customer_filter=active_customer,
            doc_type_filter=active_doc_type,
        )
        st.rerun()


# --------------------------------------------------
# PAGE 4: ACTION CENTRE & DAILY BRIEFING (HITL)
# --------------------------------------------------


def render_workflow_stepper(stage: str) -> None:
    """Display the 5-stage equal-width LangGraph workflow stepper."""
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
        pills.append(f'<div class="{cls}">{html.escape(label)}</div>')

    st.markdown(
        f'<div class="workflow-bar">{"".join(pills)}</div>',
        unsafe_allow_html=True,
    )


def render_action_centre(
    profile: FDEProfile,
    projects: list[Project],
    tasks: list[Task],
) -> None:
    """Render the LangGraph HITL Action Centre and AI Daily Briefing."""
    st.markdown(
        '<div class="section-heading">AI Daily Briefing & Human-in-the-Loop Action Centre</div>',
        unsafe_allow_html=True,
    )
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

    if stage == "idle":
        with st.container(border=True):
            st.markdown("#### Ready to Run Autonomous FDE Workflow")
            st.write(
                "FDE Copilot will evaluate your current tasks, investigate "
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
                            "profile": profile.model_dump(mode="json"),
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

    if st.session_state.pending_approval:
        pending = st.session_state.pending_approval
        details = pending["details"]

        left_col, right_col = st.columns(
            [1.35, 1], vertical_alignment="top"
        )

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
    store = get_store()
    profile, projects, tasks = store.load_workspace()

    project_by_id, task_by_id = build_lookup_maps(projects, tasks)
    scored_tasks = get_scored_tasks(tasks, projects)

    selected_page = render_sidebar(
        store, profile, projects, tasks, scored_tasks
    )
    render_hero_banner(projects, tasks, scored_tasks)

    if selected_page == "Dashboard":
        render_dashboard(
            projects, tasks, scored_tasks, project_by_id, task_by_id
        )
    elif selected_page == "My Tasks":
        render_my_tasks(
            store, projects, tasks, scored_tasks, project_by_id, task_by_id
        )
    elif selected_page == "Knowledge Assistant":
        render_knowledge_assistant(projects)
    elif selected_page == "Action Centre":
        render_action_centre(profile, projects, tasks)


if __name__ == "__main__":
    main()
