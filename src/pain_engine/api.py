from __future__ import annotations

from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import date as date_cls

from fastapi import FastAPI, HTTPException
from sqlalchemy.orm import Session

from pain_engine.config import get_settings
from pain_engine.db import get_session_factory, init_db
from pain_engine.llm.providers import build_llm_provider
from pain_engine.service import PipelineService


def create_app(
    settings=None,
    session_factory: Callable[[], Session] | None = None,
    llm_provider_factory: Callable | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    session_factory = session_factory or get_session_factory()
    llm_provider_factory = llm_provider_factory or build_llm_provider

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        init_db()
        yield

    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok"}

    @app.get("/problems/daily")
    async def daily_problems(
        date: date_cls | None = None,
        limit: int = 20,
    ):
        session = session_factory()
        try:
            service = PipelineService(session=session, settings=settings, llm=llm_provider_factory(settings))
            return service.list_daily_problems(snapshot_date=date or date_cls.today(), limit=max(1, min(limit, 100)))
        finally:
            session.close()

    @app.get("/problems/{cluster_id}")
    async def problem_detail(
        cluster_id: int,
        date: date_cls | None = None,
    ):
        session = session_factory()
        try:
            service = PipelineService(session=session, settings=settings, llm=llm_provider_factory(settings))
            detail = service.get_problem_detail(cluster_id=cluster_id, snapshot_date=date or date_cls.today())
            if detail is None:
                raise HTTPException(status_code=404, detail="Problem cluster not found for the requested date.")
            return detail
        finally:
            session.close()

    @app.get("/runs")
    async def runs():
        session = session_factory()
        try:
            service = PipelineService(session=session, settings=settings, llm=llm_provider_factory(settings))
            return service.list_runs()
        finally:
            session.close()

    return app
