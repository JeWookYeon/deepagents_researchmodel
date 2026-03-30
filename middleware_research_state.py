from __future__ import annotations

import json
from typing import Any, Callable

from langchain.agents.middleware import AgentMiddleware
from langchain.messages import ToolMessage

from state import ResearchState


class ResearchStateMiddleware(AgentMiddleware):
    state_schema = ResearchState

    def before_model(
        self,
        state: dict[str, Any],
        runtime: Any | None = None,
    ) -> dict[str, Any] | None:
        self._ensure_defaults(state)

        self._append_trace(
            state,
            {
                "stage": "before_model",
                "run_id": state.get("run_id"),
                "catalog_count": len(state.get("catalogs", [])),
                "policy_count": len(state.get("policies", [])),
                "scenario_count": len(state.get("scenarios", [])),
                "analysis_count": len(state.get("analyses", [])),
            },
        )
        return None

    def wrap_tool_call(self, request, handler: Callable):
        state = request.state
        self._ensure_defaults(state)

        tool_name = request.tool_call.get("name", "")
        tool_id = request.tool_call.get("id", "")

        self._append_trace(
            state,
            {
                "stage": "before_tool",
                "tool_name": tool_name,
                "tool_call_id": tool_id,
                "catalog_count": len(state.get("catalogs", [])),
                "policy_count": len(state.get("policies", [])),
                "scenario_count": len(state.get("scenarios", [])),
                "analysis_count": len(state.get("analyses", [])),
            },
        )

        if tool_name == "generate_scenarios":
            if not state.get("catalogs") or not state.get("policies"):
                self._append_trace(
                    state,
                    {
                        "stage": "tool_blocked",
                        "tool_name": tool_name,
                        "reason": "catalogs_or_policies_missing",
                    },
                )
                return ToolMessage(
                    content=(
                        "Tool blocked: generate_scenarios를 호출하려면 "
                        "catalogs와 policies가 먼저 준비되어야 합니다."
                    ),
                    tool_call_id=tool_id,
                )

        if tool_name == "run_top_scenario_analysis":
            if not state.get("scenarios"):
                self._append_trace(
                    state,
                    {
                        "stage": "tool_blocked",
                        "tool_name": tool_name,
                        "reason": "scenarios_missing",
                    },
                )
                return ToolMessage(
                    content=(
                        "Tool blocked: run_top_scenario_analysis를 호출하려면 "
                        "scenarios가 먼저 준비되어야 합니다."
                    ),
                    tool_call_id=tool_id,
                )

        if tool_name == "save_report":
            if not state.get("analyses"):
                self._append_trace(
                    state,
                    {
                        "stage": "tool_blocked",
                        "tool_name": tool_name,
                        "reason": "analyses_missing",
                    },
                )
                return ToolMessage(
                    content=(
                        "Tool blocked: save_report를 호출하려면 "
                        "최소 1개의 analysis가 먼저 필요합니다."
                    ),
                    tool_call_id=tool_id,
                )

        if tool_name == "collect_data_catalogs":
            failures = state.setdefault("tool_failures", {})
            count = failures.get("collect_data_catalogs_empty", 0)
            if count >= 1:
                self._append_trace(
                    state,
                    {
                        "stage": "tool_blocked",
                        "tool_name": tool_name,
                        "reason": "collect_data_catalogs_empty_repeated",
                        "failure_count": count,
                    },
                )
                return ToolMessage(
                    content=(
                        "Tool blocked: collect_data_catalogs가 이미 0건을 반환했습니다. "
                        "같은 방식의 재시도는 중단하세요."
                    ),
                    tool_call_id=tool_id,
                )

        result = handler(request)

        self._append_trace(
            state,
            {
                "stage": "after_tool",
                "tool_name": tool_name,
                "tool_call_id": tool_id,
                "catalog_count": len(state.get("catalogs", [])),
                "policy_count": len(state.get("policies", [])),
                "scenario_count": len(state.get("scenarios", [])),
                "analysis_count": len(state.get("analyses", [])),
            },
        )

        if tool_name == "collect_data_catalogs":
            try:
                content = getattr(result, "content", "")
                if isinstance(content, list):
                    content = "".join(
                        part.get("text", "") if isinstance(part, dict) else str(part)
                        for part in content
                    )

                data = json.loads(content) if content else {}
                filtered_count = data.get("catalog_filtered_count", 0)
                if filtered_count == 0:
                    failures = state.setdefault("tool_failures", {})
                    failures["collect_data_catalogs_empty"] = (
                        failures.get("collect_data_catalogs_empty", 0) + 1
                    )
            except Exception as e:
                self._append_trace(
                    state,
                    {
                        "stage": "after_tool_parse_error",
                        "tool_name": tool_name,
                        "error": repr(e),
                    },
                )

        return result

    @staticmethod
    def _append_trace(state: dict[str, Any], item: dict[str, Any]) -> None:
        trace = state.setdefault("tool_trace", [])
        trace.append(item)
        if len(trace) > 20:
            del trace[:-20]

    @staticmethod
    def _ensure_defaults(state: dict[str, Any]) -> None:
        state.setdefault("messages", [])
        state.setdefault("run_id", None)

        state.setdefault("catalogs", [])
        state.setdefault("raw_catalogs", [])
        state.setdefault("policies", [])
        state.setdefault("scenarios", [])
        state.setdefault("analyses", [])

        state.setdefault("report_path", None)

        state.setdefault("catalog_debug", {})
        state.setdefault("policy_debug", {})
        state.setdefault("tool_trace", [])
        state.setdefault("tool_failures", {})

        state.setdefault("env_debug", {})
        state.setdefault("transport_debug_path", None)
        state.setdefault("tavily_error_count", 0)
        state.setdefault("crawl_request_count", 0)
        state.setdefault("crawl_matched_total", 0)
        state.setdefault("policy_tavily_error_count", 0)
        state.setdefault("debug_notes", [])