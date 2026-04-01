from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from pain_engine.db import Base


def _utcnow() -> datetime:
    return datetime.now(tz=UTC).replace(tzinfo=None)


class SourceRecord(Base):
    __tablename__ = "source_records"
    __table_args__ = (UniqueConstraint("source", "external_id", name="uq_source_external_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(32), index=True)
    external_id: Mapped[str] = mapped_column(String(128))
    author: Mapped[str | None] = mapped_column(String(128), nullable=True)
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    body: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(String(1024))
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    ingested_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, index=True)
    filter_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    extracted_problems: Mapped[list["ExtractedProblem"]] = relationship(back_populates="source_record")


class ExtractedProblem(Base):
    __tablename__ = "extracted_problems"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_record_id: Mapped[int] = mapped_column(ForeignKey("source_records.id"), index=True)
    problem: Mapped[str] = mapped_column(Text)
    target_audience: Mapped[str] = mapped_column(String(255))
    urgency: Mapped[float] = mapped_column(Float)
    validity: Mapped[float] = mapped_column(Float)
    software_suitability: Mapped[float] = mapped_column(Float)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    normalized_problem: Mapped[str] = mapped_column(Text, index=True)
    cluster_id: Mapped[int | None] = mapped_column(ForeignKey("problem_clusters.id"), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    source_record: Mapped[SourceRecord] = relationship(back_populates="extracted_problems")
    cluster: Mapped["ProblemCluster | None"] = relationship(
        back_populates="problems",
        foreign_keys=[cluster_id],
    )


class ProblemCluster(Base):
    __tablename__ = "problem_clusters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    canonical_problem: Mapped[str] = mapped_column(Text)
    target_audience: Mapped[str] = mapped_column(String(255))
    representative_problem_id: Mapped[int | None] = mapped_column(ForeignKey("extracted_problems.id"), nullable=True)
    frequency: Mapped[int] = mapped_column(Integer, default=0)
    source_diversity: Mapped[int] = mapped_column(Integer, default=0)
    avg_urgency: Mapped[float] = mapped_column(Float, default=0.0)
    avg_validity: Mapped[float] = mapped_column(Float, default=0.0)
    avg_software_suitability: Mapped[float] = mapped_column(Float, default=0.0)
    embedding: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, onupdate=_utcnow)

    problems: Mapped[list[ExtractedProblem]] = relationship(
        back_populates="cluster",
        foreign_keys=[ExtractedProblem.cluster_id],
    )


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_name: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(32), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    details_json: Mapped[dict] = mapped_column(JSON, default=dict)


class DailySnapshot(Base):
    __tablename__ = "daily_snapshots"
    __table_args__ = (UniqueConstraint("snapshot_date", name="uq_snapshot_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_date: Mapped[date] = mapped_column(Date, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    ranked_problems: Mapped[list["RankedProblem"]] = relationship(back_populates="snapshot", cascade="all, delete-orphan")


class RankedProblem(Base):
    __tablename__ = "ranked_problems"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("daily_snapshots.id"), index=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("problem_clusters.id"), index=True)
    rank_position: Mapped[int] = mapped_column(Integer)
    rank_score: Mapped[float] = mapped_column(Float)
    evidence_count: Mapped[int] = mapped_column(Integer)

    snapshot: Mapped[DailySnapshot] = relationship(back_populates="ranked_problems")
