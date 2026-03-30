from __future__ import annotations

import json
from typing import Any

from langchain.tools import ToolRuntime, tool
from langchain.messages import ToolMessage
from langgraph.types import Command

from research_core import (
    collect_data_catalogs_core,
    collect_policy_events_core,
    generate_scenarios_core,
    pick_top_scenario_id,
    run_simple_analysis_core,
    save_report_core,
)


def _as_tool_message_content(result: Any) -> str:
    if isinstance(result, str):
        return result
    try:
        return json.dumps(result, ensure_ascii=False)
    except Exception:
        return str(result)


@tool
def collect_data_catalogs(runtime: ToolRuntime) -> Command:
    """임상검사/수탁기업 관련 데이터 카탈로그를 수집한다."""
    state = runtime.state
    result = collect_data_catalogs_core(state)

    return Command(
        update={
            "catalogs": state.get("catalogs", []),
            "raw_catalogs": state.get("raw_catalogs", []),
            "catalog_debug": state.get("catalog_debug", {}),
            "tool_failures": state.get("tool_failures", {}),
            "transport_debug_path": state.get("transport_debug_path"),
            "tavily_error_count": state.get("tavily_error_count", 0),
            "crawl_request_count": state.get("crawl_request_count", 0),
            "crawl_matched_total": state.get("crawl_matched_total", 0),
            "messages": [
                ToolMessage(
                    content=_as_tool_message_content(result),
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )


@tool
def collect_policy_events(runtime: ToolRuntime) -> Command:
    """임상검사/수탁기업 영향 가능성이 있는 정책/고시/보도자료를 수집한다."""
    state = runtime.state
    result = collect_policy_events_core(state)

    return Command(
        update={
            "policies": state.get("policies", []),
            "policy_debug": state.get("policy_debug", {}),
            "policy_tavily_error_count": state.get("policy_tavily_error_count", 0),
            "messages": [
                ToolMessage(
                    content=_as_tool_message_content(result),
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )


@tool
def generate_scenarios(runtime: ToolRuntime) -> Command:
    """수집된 데이터와 정책을 연결해 후보 시나리오를 최대 5개 생성한다."""
    state = runtime.state
    result = generate_scenarios_core(state)

    return Command(
        update={
            "scenarios": state.get("scenarios", []),
            "messages": [
                ToolMessage(
                    content=_as_tool_message_content(result),
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )


@tool
def run_top_scenario_analysis(runtime: ToolRuntime) -> Command:
    """현재 시나리오 중 우선순위가 가장 높은 1개를 선택해 간단 분석을 수행한다."""
    state = runtime.state
    scenario_id = pick_top_scenario_id(state)

    if not scenario_id:
        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content="분석할 시나리오가 없습니다.",
                        tool_call_id=runtime.tool_call_id,
                    )
                ]
            }
        )

    result = run_simple_analysis_core(state, scenario_id)

    return Command(
        update={
            "analyses": state.get("analyses", []),
            "messages": [
                ToolMessage(
                    content=_as_tool_message_content(result),
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )


@tool
def save_report(runtime: ToolRuntime) -> Command:
    """현재까지의 수집/시나리오/분석 결과를 보고서로 저장한다."""
    state = runtime.state
    result = save_report_core(state)

    return Command(
        update={
            "report_path": state.get("report_path"),
            "messages": [
                ToolMessage(
                    content=_as_tool_message_content(result),
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )