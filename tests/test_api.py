from __future__ import annotations

from datetime import UTC, datetime

import pytest
from httpx import ASGITransport, AsyncClient

from pain_engine.llm.providers import MockLLMProvider
from pain_engine.schemas import SourceItem
from pain_engine.service import PipelineService


@pytest.mark.anyio
async def test_daily_problem_endpoint_returns_ranked_items(api_app, session_factory, settings) -> None:
    session = session_factory()
    try:
        PipelineService(session=session, settings=settings, llm=MockLLMProvider()).run_daily(
            [
                SourceItem(
                    source="reddit",
                    external_id="p1",
                    author="user",
                    title="I hate manually rescheduling clients",
                    body="I wish there was software to automate this annoying process.",
                    url="https://reddit.com/p1",
                    created_at=datetime.now(tz=UTC).replace(tzinfo=None),
                    score=12,
                    metadata={"subreddit": "smallbusiness"},
                )
            ]
        )
    finally:
        session.close()

    async with AsyncClient(transport=ASGITransport(app=api_app), base_url="http://test") as client:
        response = await client.get("/problems/daily")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    assert payload[0]["problem"]


@pytest.mark.anyio
async def test_problem_detail_returns_supporting_records(api_app, session_factory, settings) -> None:
    session = session_factory()
    try:
        PipelineService(session=session, settings=settings, llm=MockLLMProvider()).run_daily(
            [
                SourceItem(
                    source="reddit",
                    external_id="p2",
                    author="user",
                    title="Why isn't there an easier contract approval tool?",
                    body="Manual approval chasing is frustrating for our startup.",
                    url="https://reddit.com/p2",
                    created_at=datetime.now(tz=UTC).replace(tzinfo=None),
                    score=4,
                    metadata={"subreddit": "entrepreneur"},
                )
            ]
        )
    finally:
        session.close()
    async with AsyncClient(transport=ASGITransport(app=api_app), base_url="http://test") as client:
        daily = (await client.get("/problems/daily")).json()
        response = await client.get(f"/problems/{daily[0]['cluster_id']}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["supporting_records"][0]["url"] == "https://reddit.com/p2"
