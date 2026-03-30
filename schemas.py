from typing import Optional, List
from pydantic import BaseModel, Field


class DatasetMeta(BaseModel):
    dataset_id: str
    name: str
    provider: str
    description: Optional[str] = None
    period: Optional[str] = None
    file_format: Optional[str] = None
    source_url: str
    collected_at: str
    relevance_note: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)


class PolicyEvent(BaseModel):
    policy_id: str
    policy_name: str
    source_org: str
    published_at: str
    source_url: str
    summary: str
    affected_area: List[str] = Field(default_factory=list)
    impact_direction: Optional[str] = None
    linked_dataset_candidates: List[str] = Field(default_factory=list)


class ScenarioCandidate(BaseModel):
    scenario_id: str
    title: str
    question: str
    rationale: str
    related_datasets: List[str] = Field(default_factory=list)
    related_policies: List[str] = Field(default_factory=list)
    expected_value: str
    feasibility: str
    priority_score: Optional[float] = None


class RunState(BaseModel):
    run_id: str
    dataset_files: List[str] = Field(default_factory=list)
    policy_files: List[str] = Field(default_factory=list)
    scenario_files: List[str] = Field(default_factory=list)
    report_files: List[str] = Field(default_factory=list)