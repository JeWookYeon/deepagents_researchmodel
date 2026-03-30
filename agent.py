from pathlib import Path

from deepagents import create_deep_agent

from middleware_research_state import ResearchStateMiddleware
from state import ResearchState
from agent_tools import (
    collect_data_catalogs,
    collect_policy_events,
    generate_scenarios,
    run_top_scenario_analysis,
    save_report,
)


def load_prompt(name: str) -> str:
    path = Path("prompts") / name
    return path.read_text(encoding="utf-8")


def build_agent():
    system_prompt = load_prompt("supervisor.txt")

    agent = create_deep_agent(
        model="openai:gpt-4o-mini",
        tools=[
            collect_data_catalogs,
            collect_policy_events,
            generate_scenarios,
            run_top_scenario_analysis,
            save_report,
        ],
        middleware=[
            ResearchStateMiddleware(),
        ],
        system_prompt=system_prompt,
    )
    return agent