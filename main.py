import json

from dotenv import load_dotenv

from agent import build_agent
from storage import FileBackend, make_run_id, create_run_dirs

load_dotenv()


def main() -> None:
    backend = FileBackend("outputs")
    run_id = make_run_id()
    create_run_dirs(backend, run_id)

    agent = build_agent()

    user_task = """
    1. 임상검사/수탁기업 관련 데이터 카탈로그를 수집하라.
    2. 최근 정책/제도 변화를 수집하라.
    3. 둘을 연결해서 분석 후보 시나리오를 5개 생성하라.
    4. 생성된 시나리오 중 우선순위가 가장 높은 1개를 선택해 간단한 영향 분석을 수행하라.
    5. 최종 결과를 구조화해서 정리하고 save_report 도구를 호출해 보고서를 저장하라.
    """

    result = agent.invoke(
        {
            "messages": [
                {"role": "user", "content": user_task}
            ],
            "run_id": run_id,
            "catalogs": [],
            "policies": [],
            "scenarios": [],
            "analyses": [],
            "report_path": None,
        }
    )

    backend.write_text(
        f"reports/{run_id}/agent_result.json",
        json.dumps(result, ensure_ascii=False, indent=2, default=str)
    )

    print(f"[DONE] run_id={run_id}")
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()