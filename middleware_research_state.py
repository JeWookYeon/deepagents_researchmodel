from __future__ import annotations

from typing import Any

from langchain.agents.middleware import AgentMiddleware
from state import ResearchState


class ResearchStateMiddleware(AgentMiddleware[ResearchState]):
    state_schema = ResearchState

    def before_model(self, state: ResearchState, runtime) -> dict[str, Any] | None:
        if state.get("run_id") is None:
            state["run_id"] = None
        if state.get("catalogs") is None:
            state["catalogs"] = []
        if state.get("policies") is None:
            state["policies"] = []
        if state.get("scenarios") is None:
            state["scenarios"] = []
        if state.get("analyses") is None:
            state["analyses"] = []
        if state.get("report_path") is None:
            state["report_path"] = None
        return None