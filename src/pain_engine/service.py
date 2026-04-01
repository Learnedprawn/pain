from __future__ import annotations

from collections import Counter
from datetime import UTC, date, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from pain_engine.config import Settings
from pain_engine.llm.base import LLMProvider
from pain_engine.models import DailySnapshot, ExtractedProblem, PipelineRun, ProblemCluster, RankedProblem, SourceRecord
from pain_engine.pipeline.clustering import ClusterCandidate, group_problem_ids
from pain_engine.pipeline.filtering import looks_like_pain_point
from pain_engine.pipeline.ranking import compute_rank_score
from pain_engine.schemas import ProblemDetail, ProblemSummary, RunSummary, SourceItem
from pain_engine.utils import normalize_problem_text


def _utcnow() -> datetime:
    return datetime.now(tz=UTC).replace(tzinfo=None)


class PipelineService:
    def __init__(self, session: Session, settings: Settings, llm: LLMProvider):
        self.session = session
        self.settings = settings
        self.llm = llm

    def create_run(self, job_name: str) -> PipelineRun:
        run = PipelineRun(job_name=job_name, status="running", started_at=_utcnow(), details_json={})
        self.session.add(run)
        self.session.commit()
        self.session.refresh(run)
        return run

    def finalize_run(self, run: PipelineRun, status: str, details: dict | None = None) -> None:
        run.status = status
        run.finished_at = _utcnow()
        if details is not None:
            run.details_json = details
        self.session.add(run)
        self.session.commit()

    def ingest_items(self, items: list[SourceItem]) -> int:
        inserted = 0
        for item in items:
            exists = self.session.scalar(
                select(SourceRecord).where(
                    SourceRecord.source == item.source,
                    SourceRecord.external_id == item.external_id,
                )
            )
            if exists:
                continue
            self.session.add(
                SourceRecord(
                    source=item.source,
                    external_id=item.external_id,
                    author=item.author,
                    title=item.title,
                    body=item.body,
                    url=item.url,
                    created_at=item.created_at,
                    score=item.score,
                    metadata_json=item.metadata,
                )
            )
            inserted += 1
        self.session.commit()
        return inserted

    def run_filter_stage(self) -> int:
        count = 0
        records = self.session.scalars(select(SourceRecord).where(SourceRecord.filter_passed.is_(None))).all()
        for record in records:
            text = " ".join(part for part in [record.title, record.body] if part)
            record.filter_passed = looks_like_pain_point(text)
            self.session.add(record)
            count += 1
        self.session.commit()
        return count

    def run_extraction_stage(self) -> int:
        inserted = 0
        records = self.session.scalars(
            select(SourceRecord)
            .where(SourceRecord.filter_passed.is_(True))
            .where(~SourceRecord.extracted_problems.any())
        ).all()
        for record in records:
            text = " ".join(part for part in [record.title, record.body] if part)
            extracted = self.llm.extract_problem(text)
            if extracted.validity < self.settings.min_validity_score:
                continue
            if extracted.software_suitability < self.settings.min_software_suitability_score:
                continue
            self.session.add(
                ExtractedProblem(
                    source_record_id=record.id,
                    problem=extracted.problem,
                    target_audience=extracted.target_audience,
                    urgency=extracted.urgency,
                    validity=extracted.validity,
                    software_suitability=extracted.software_suitability,
                    rationale=extracted.rationale,
                    embedding=self.llm.embed_text(extracted.problem),
                    normalized_problem=normalize_problem_text(extracted.problem),
                )
            )
            inserted += 1
        self.session.commit()
        return inserted

    def run_clustering_stage(self) -> int:
        problems = self.session.scalars(select(ExtractedProblem)).all()
        if not problems:
            return 0

        for problem in problems:
            problem.cluster_id = None
            self.session.add(problem)
        self.session.flush()
        self.session.execute(delete(RankedProblem))
        self.session.execute(delete(ProblemCluster))
        self.session.commit()

        candidates = [
            ClusterCandidate(
                problem_id=problem.id,
                problem=problem.problem,
                target_audience=problem.target_audience,
                source=problem.source_record.source,
                urgency=problem.urgency,
                validity=problem.validity,
                software_suitability=problem.software_suitability,
                embedding=problem.embedding or self.llm.embed_text(problem.problem),
            )
            for problem in problems
        ]
        grouped = group_problem_ids(candidates, similarity_threshold=self.settings.cluster_similarity_threshold)
        cluster_count = 0
        for group in grouped:
            if len(group) < self.settings.min_cluster_support:
                continue
            representative = group[0]
            sources = {item.source for item in group}
            cluster = ProblemCluster(
                canonical_problem=representative.problem,
                target_audience=representative.target_audience,
                representative_problem_id=representative.problem_id,
                frequency=len(group),
                source_diversity=len(sources),
                avg_urgency=sum(item.urgency for item in group) / len(group),
                avg_validity=sum(item.validity for item in group) / len(group),
                avg_software_suitability=sum(item.software_suitability for item in group) / len(group),
                embedding=representative.embedding,
            )
            self.session.add(cluster)
            self.session.flush()
            for item in group:
                problem = next(problem for problem in problems if problem.id == item.problem_id)
                problem.cluster_id = cluster.id
                self.session.add(problem)
            cluster_count += 1
        self.session.commit()
        return cluster_count

    def run_ranking_stage(self, snapshot_date: date | None = None) -> int:
        snapshot_date = snapshot_date or date.today()
        clusters = self.session.scalars(select(ProblemCluster).order_by(ProblemCluster.frequency.desc())).all()
        snapshot = self.session.scalar(select(DailySnapshot).where(DailySnapshot.snapshot_date == snapshot_date))
        if snapshot is None:
            snapshot = DailySnapshot(snapshot_date=snapshot_date)
            self.session.add(snapshot)
            self.session.flush()
        else:
            self.session.execute(delete(RankedProblem).where(RankedProblem.snapshot_id == snapshot.id))
            self.session.flush()

        ranked_total = 0
        for index, cluster in enumerate(clusters, start=1):
            rank_score = compute_rank_score(
                frequency=cluster.frequency,
                source_diversity=cluster.source_diversity,
                urgency=cluster.avg_urgency,
                validity=cluster.avg_validity,
                software_suitability=cluster.avg_software_suitability,
            )
            self.session.add(
                RankedProblem(
                    snapshot_id=snapshot.id,
                    cluster_id=cluster.id,
                    rank_position=index,
                    rank_score=rank_score,
                    evidence_count=cluster.frequency,
                )
            )
            ranked_total += 1
        self.session.commit()
        return ranked_total

    def run_daily(self, items: list[SourceItem]) -> dict:
        details = {
            "ingested": self.ingest_items(items),
            "filtered": self.run_filter_stage(),
            "extracted": self.run_extraction_stage(),
            "clustered": self.run_clustering_stage(),
            "ranked": self.run_ranking_stage(),
        }
        return details

    def list_daily_problems(self, snapshot_date: date, limit: int = 20) -> list[ProblemSummary]:
        snapshot = self.session.scalar(select(DailySnapshot).where(DailySnapshot.snapshot_date == snapshot_date))
        if snapshot is None:
            return []
        ranked = self.session.scalars(
            select(RankedProblem)
            .where(RankedProblem.snapshot_id == snapshot.id)
            .order_by(RankedProblem.rank_position.asc())
            .limit(limit)
        ).all()
        return [self._build_problem_summary(entry, snapshot_date) for entry in ranked]

    def get_problem_detail(self, cluster_id: int, snapshot_date: date | None = None) -> ProblemDetail | None:
        cluster = self.session.get(ProblemCluster, cluster_id)
        if cluster is None:
            return None
        snapshot_date = snapshot_date or date.today()
        ranked = self.session.scalar(
            select(RankedProblem)
            .join(DailySnapshot, RankedProblem.snapshot_id == DailySnapshot.id)
            .where(RankedProblem.cluster_id == cluster_id, DailySnapshot.snapshot_date == snapshot_date)
        )
        if ranked is None:
            return None
        summary = self._build_problem_summary(ranked, snapshot_date)
        supporting_records = []
        for problem in cluster.problems:
            supporting_records.append(
                {
                    "source_record_id": problem.source_record_id,
                    "source": problem.source_record.source,
                    "url": problem.source_record.url,
                    "title": problem.source_record.title,
                    "body": problem.source_record.body,
                }
            )
        return ProblemDetail(**summary.model_dump(), supporting_records=supporting_records)

    def list_runs(self) -> list[RunSummary]:
        runs = self.session.scalars(select(PipelineRun).order_by(PipelineRun.started_at.desc())).all()
        return [
            RunSummary(
                id=run.id,
                job_name=run.job_name,
                status=run.status,
                started_at=run.started_at,
                finished_at=run.finished_at,
                details=run.details_json,
            )
            for run in runs
        ]

    def _build_problem_summary(self, ranked: RankedProblem, snapshot_date: date) -> ProblemSummary:
        cluster = self.session.get(ProblemCluster, ranked.cluster_id)
        if cluster is None:
            raise ValueError(f"Cluster {ranked.cluster_id} not found.")
        examples = [problem.source_record.url for problem in cluster.problems[:3]]
        sources = sorted(Counter(problem.source_record.source for problem in cluster.problems).keys())
        return ProblemSummary(
            cluster_id=cluster.id,
            problem=cluster.canonical_problem,
            target_audience=cluster.target_audience,
            rank_score=ranked.rank_score,
            frequency=cluster.frequency,
            urgency=cluster.avg_urgency,
            validity=cluster.avg_validity,
            software_suitability=cluster.avg_software_suitability,
            representative_examples=examples,
            sources=sources,
            snapshot_date=snapshot_date,
        )
