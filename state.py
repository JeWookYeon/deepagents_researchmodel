from typing import Any
from langchain.agents.middleware import AgentState


class ResearchState(AgentState):
    run_id: str | None
    catalogs: list[dict[str, Any]]
    policies: list[dict[str, Any]]
    scenarios: list[dict[str, Any]]
    analyses: list[dict[str, Any]]
    report_path: str | None