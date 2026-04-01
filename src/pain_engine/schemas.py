from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class SourceItem(BaseModel):
    source: str
    external_id: str
    author: str | None = None
    title: str | None = None
    body: str
    url: str
    created_at: datetime
    score: int | None = None
    metadata: dict = Field(default_factory=dict)


class ExtractionResult(BaseModel):
    problem: str
    target_audience: str
    urgency: float = Field(ge=0, le=1)
    validity: float = Field(ge=0, le=1)
    software_suitability: float = Field(ge=0, le=1)
    rationale: str | None = None


class ProblemSummary(BaseModel):
    cluster_id: int
    problem: str
    target_audience: str
    rank_score: float
    frequency: int
    urgency: float
    validity: float
    software_suitability: float
    representative_examples: list[str]
    sources: list[str]
    snapshot_date: date


class ProblemDetail(ProblemSummary):
    supporting_records: list[dict]


class RunSummary(BaseModel):
    id: int
    job_name: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    details: dict

