from __future__ import annotations

import operator
from typing import Any, Annotated

from langchain.agents.middleware import AgentState


class ResearchState(AgentState):
    run_id: str | None

    catalogs: list[dict[str, Any]]
    raw_catalogs: list[dict[str, Any]]
    policies: list[dict[str, Any]]
    scenarios: list[dict[str, Any]]
    analyses: list[dict[str, Any]]

    report_path: str | None

    catalog_debug: dict[str, Any]
    policy_debug: dict[str, Any]

    # 기존 debug dict를 평평한 키로 분해
    env_debug: dict[str, Any]
    transport_debug_path: str | None
    tavily_error_count: int
    crawl_request_count: int
    crawl_matched_total: int
    policy_tavily_error_count: int

    # 누적 로그성 필드
    debug_notes: Annotated[list[str], operator.add]
    tool_trace: Annotated[list[dict[str, Any]], operator.add]

    tool_failures: dict[str, Any]