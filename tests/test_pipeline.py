from __future__ import annotations

from datetime import UTC, datetime

from pain_engine.pipeline.filtering import looks_like_pain_point
from pain_engine.pipeline.ranking import compute_rank_score
from pain_engine.schemas import SourceItem


def test_heuristic_filter_detects_pain_language() -> None:
    assert looks_like_pain_point("I wish there was a tool for this repetitive invoice workflow.")
    assert not looks_like_pain_point("We are hiring a staff engineer.")


def test_rank_score_favors_frequency_and_quality() -> None:
    higher = compute_rank_score(4, 2, 0.8, 0.9, 0.9)
    lower = compute_rank_score(1, 1, 0.6, 0.7, 0.7)
    assert higher > lower


def test_daily_pipeline_creates_cluster_and_snapshot(service) -> None:
    items = [
        SourceItem(
            source="reddit",
            external_id="a1",
            author="user1",
            title="I wish reconciling invoices was automated",
            body="This is annoying and a waste of time for my freelance business.",
            url="https://reddit.com/a1",
            created_at=datetime.now(tz=UTC).replace(tzinfo=None),
            score=10,
            metadata={"subreddit": "freelance"},
        ),
        SourceItem(
            source="reddit",
            external_id="a2",
            author="user2",
            title="Why isn't there software for invoice reconciliation?",
            body="Manually matching payments is frustrating every week.",
            url="https://reddit.com/a2",
            created_at=datetime.now(tz=UTC).replace(tzinfo=None),
            score=15,
            metadata={"subreddit": "smallbusiness"},
        ),
    ]

    details = service.run_daily(items)

    assert details["ingested"] == 2
    assert details["extracted"] == 2
    assert details["clustered"] >= 1
    assert details["ranked"] >= 1
    problems = service.list_daily_problems(snapshot_date=datetime.today().date())
    assert len(problems) == 1
    assert problems[0].frequency == 2
