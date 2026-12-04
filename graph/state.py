from typing import TypedDict, Any


from typing import TypedDict, Any


class FDEAgentState(TypedDict):
    profile: dict[str, Any]
    projects: list[dict[str, Any]]
    tasks: list[dict[str, Any]]
    scored_tasks: list[dict[str, Any]]

    # RAG knowledge assistant results
    knowledge_answer: str
    knowledge_sources: list[str]

    daily_briefing: str
    errors: list[str]
    approval_status: str
    action_result: dict[str, Any]
