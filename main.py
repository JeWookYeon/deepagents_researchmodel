from __future__ import annotations

import json
import os

from dotenv import load_dotenv

from agent import build_agent
from storage import FileBackend, make_run_id, create_run_dirs
from research_core import pick_top_scenario_id, run_simple_analysis_core, save_report_core


load_dotenv()


def main() -> None:
    backend = FileBackend("outputs")
    run_id = make_run_id()
    create_run_dirs(backend, run_id)

    print("TAVILY_API_KEY loaded:", bool(os.getenv("TAVILY_API_KEY")))
    print("OPENAI_API_KEY loaded:", bool(os.getenv("OPENAI_API_KEY")))
    print("run_id:", run_id)

    agent = build_agent()

    user_task = """
    1. 임상검사/수탁기업 관련 데이터 카탈로그를 수집하라.
    2. 최근 정책/제도 변화를 수집하라.
    3. 둘을 연결해서 분석 후보 시나리오를 5개 생성하라.
    4. 생성된 시나리오 중 우선순위가 가장 높은 1개를 선택해 간단한 영향 분석을 수행하라.
    5. 최종 결과를 구조화해서 정리하고 save_report 도구를 호출해 보고서를 저장하라.
    """

    initial_state = {
        "messages": [{"role": "user", "content": user_task}],
        "run_id": run_id,
        "catalogs": [],
        "raw_catalogs": [],
        "policies": [],
        "scenarios": [],
        "analyses": [],
        "report_path": None,
        "catalog_debug": {},
        "policy_debug": {},
        "tool_trace": [],
        "tool_failures": {},
        "env_debug": {
            "TAVILY_API_KEY_loaded": bool(os.getenv("TAVILY_API_KEY")),
            "OPENAI_API_KEY_loaded": bool(os.getenv("OPENAI_API_KEY")),
        },
        "transport_debug_path": None,
        "tavily_error_count": 0,
        "crawl_request_count": 0,
        "crawl_matched_total": 0,
        "policy_tavily_error_count": 0,
        "debug_notes": [],
    }

    result = agent.invoke(initial_state)

    if not result.get("analyses") and result.get("scenarios"):
        top_scenario_id = pick_top_scenario_id(result)
        if top_scenario_id:
            run_simple_analysis_core(result, top_scenario_id)

    if not result.get("report_path"):
        save_report_core(result)

    backend.write_text(
        f"reports/{result.get('run_id')}/agent_result.json",
        json.dumps(result, ensure_ascii=False, indent=2, default=str),
    )

    print(f"[DONE] run_id={result.get('run_id')}")
    print(f"report_path={result.get('report_path')}")
    print(
        "summary:",
        json.dumps(
            {
                "catalog_raw_count": result.get("catalog_debug", {}).get("raw_total_count"),
                "catalog_filtered_count": result.get("catalog_debug", {}).get("filtered_count"),
                "policy_count": result.get("policy_debug", {}).get("policy_total_count"),
                "tool_trace_count": len(result.get("tool_trace", [])),
                "tavily_error_count": result.get("tavily_error_count"),
                "policy_tavily_error_count": result.get("policy_tavily_error_count"),
                "crawl_request_count": result.get("crawl_request_count"),
                "crawl_matched_total": result.get("crawl_matched_total"),
                "transport_debug_path": result.get("transport_debug_path"),
            },
            ensure_ascii=False,
            indent=2,
        ),
    )


if __name__ == "__main__":
    main()