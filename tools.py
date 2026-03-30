from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from schemas import DatasetMeta, PolicyEvent


def collect_data_catalogs() -> dict:
    """임상검사/수탁기업 관련 데이터 카탈로그를 수집하고 state용 payload를 반환한다."""
    items = [
        DatasetMeta(
            dataset_id=str(uuid4()),
            name="국가건강검진 수검 현황",
            provider="예시 기관",
            description="검진 수검 규모 추이 파악용",
            period="2021-2025",
            file_format="CSV",
            source_url="https://example.org/dataset1",
            collected_at=datetime.now().isoformat(),
            relevance_note="검진 정책 변화와 검사 수요 연결 가능",
            keywords=["건강검진", "검사수요", "추이"],
        ),
        DatasetMeta(
            dataset_id=str(uuid4()),
            name="감염병 발생 통계",
            provider="예시 기관",
            description="질병 증가 추세 파악용",
            period="2021-2025",
            file_format="CSV",
            source_url="https://example.org/dataset2",
            collected_at=datetime.now().isoformat(),
            relevance_note="질병 추세와 특정 검사량 연결 가능",
            keywords=["감염병", "질병추세", "검사수요"],
        ),
    ]
    return {"catalogs": [x.model_dump() for x in items]}


def collect_policy_events() -> dict:
    """임상검사 산업에 영향을 줄 수 있는 정책 이벤트를 수집하고 state용 payload를 반환한다."""
    items = [
        PolicyEvent(
            policy_id=str(uuid4()),
            policy_name="건강검진 제도 개편 관련 정책",
            source_org="예시 기관",
            published_at="2026-03-01",
            source_url="https://example.org/policy1",
            summary="검진 항목과 운영 방식 변화 가능성",
            affected_area=["건강검진", "검사수요"],
            impact_direction="increase",
            linked_dataset_candidates=[],
        ),
        PolicyEvent(
            policy_id=str(uuid4()),
            policy_name="검사수가 조정 관련 고시",
            source_org="예시 기관",
            published_at="2026-02-15",
            source_url="https://example.org/policy2",
            summary="특정 검사군의 수익성 변화 가능성",
            affected_area=["검사수가", "수탁기관"],
            impact_direction="mixed",
            linked_dataset_candidates=[],
        ),
    ]
    return {"policies": [x.model_dump() for x in items]}


def generate_scenarios(catalogs: list[dict], policies: list[dict]) -> dict:
    """수집한 카탈로그와 정책 이벤트를 바탕으로 분석 시나리오를 생성한다."""
    scenarios: list[dict] = []

    for p in policies:
        area_text = " ".join(p.get("affected_area", []))

        if "검사수가" in area_text:
            scenarios.append(
                {
                    "scenario_id": str(uuid4()),
                    "title": "검사수가 조정이 특정 검사군 수익성에 미치는 영향",
                    "question": "수가 조정이 수탁검사 기업의 검사 포트폴리오 수익성에 어떤 변화를 주는가?",
                    "rationale": "정책 이벤트와 검사 관련 데이터 간 직접 연결 가능성이 높음",
                    "related_datasets": [c["dataset_id"] for c in catalogs[:1]],
                    "related_policies": [p["policy_id"]],
                    "expected_value": "수익성 민감 영역 탐색",
                    "feasibility": "high",
                    "priority_score": 0.90,
                }
            )

        if "건강검진" in area_text or "검사수요" in area_text:
            scenarios.append(
                {
                    "scenario_id": str(uuid4()),
                    "title": "검진 정책 변화가 검사 수요에 미치는 영향",
                    "question": "검진 제도 변화가 민간 수탁검사 수요 증가로 이어질 수 있는가?",
                    "rationale": "정책-검사 수요-기업 관점 연결이 가능함",
                    "related_datasets": [c["dataset_id"] for c in catalogs],
                    "related_policies": [p["policy_id"]],
                    "expected_value": "시장 수요 추세 파악",
                    "feasibility": "high",
                    "priority_score": 0.85,
                }
            )

    scenarios = sorted(scenarios, key=lambda x: x["priority_score"], reverse=True)[:5]
    return {"scenarios": scenarios}


def run_simple_analysis(selected_scenario_id: str) -> dict:
    """선택한 시나리오 ID를 기준으로 간단한 분석을 수행한다."""
    return {
        "analyses": [
            {
                "scenario_id": selected_scenario_id,
                "summary": "선택된 시나리오에 대한 1차 분석 결과",
                "insight": "정책 변화와 데이터 연결 가능성이 높습니다."
            }
        ]
    }


def save_report(
    run_id: str,
    catalogs: list[dict],
    policies: list[dict],
    scenarios: list[dict],
    analyses: list[dict],
) -> dict:
    """현재 state의 결과를 reports 폴더 아래 JSON과 Markdown 보고서로 저장한다."""
    out_dir = Path("outputs") / "reports" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    report_json = {
        "run_id": run_id,
        "catalogs": catalogs,
        "policies": policies,
        "scenarios": scenarios,
        "analyses": analyses,
        "saved_at": datetime.now().isoformat(),
    }

    json_path = out_dir / "structured_report.json"
    json_path.write_text(
        json.dumps(report_json, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    md_lines: list[str] = [
        f"# 분석 보고서 ({run_id})",
        "",
        "## 데이터 카탈로그",
    ]
    for c in catalogs:
        md_lines.extend(
            [
                f"- **{c['name']}**",
                f"  - provider: {c['provider']}",
                f"  - period: {c['period']}",
                f"  - source_url: {c['source_url']}",
            ]
        )

    md_lines.append("")
    md_lines.append("## 정책 이벤트")
    for p in policies:
        md_lines.extend(
            [
                f"- **{p['policy_name']}**",
                f"  - source_org: {p['source_org']}",
                f"  - published_at: {p['published_at']}",
                f"  - source_url: {p['source_url']}",
            ]
        )

    md_lines.append("")
    md_lines.append("## 시나리오")
    for s in scenarios:
        md_lines.extend(
            [
                f"- **{s['title']}**",
                f"  - question: {s['question']}",
                f"  - priority_score: {s['priority_score']}",
            ]
        )

    md_lines.append("")
    md_lines.append("## 분석 결과")
    for a in analyses:
        md_lines.extend(
            [
                f"- **{a.get('title', a['scenario_id'])}**",
                f"  - summary: {a.get('summary', '')}",
                f"  - insight: {a.get('insight', '')}",
            ]
        )

    md_path = out_dir / "report.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return {
        "report_path": str(md_path),
        "saved_files": [str(json_path), str(md_path)],
    }