from __future__ import annotations

from collections.abc import Generator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from pain_engine.api import create_app
from pain_engine.config import Settings
from pain_engine.db import Base
from pain_engine.llm.providers import MockLLMProvider
from pain_engine.service import PipelineService


@pytest.fixture()
def settings() -> Settings:
    return Settings(
        database_url="sqlite:///test.db",
        llm_provider="mock",
        min_cluster_support=1,
        cluster_similarity_threshold=0.80,
    )


@pytest.fixture()
def session_factory(tmp_path, settings: Settings):
    database_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{database_path}", future=True, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    return TestingSessionLocal


@pytest.fixture()
def session(session_factory) -> Generator[Session, None, None]:
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def service(session: Session, settings: Settings) -> PipelineService:
    return PipelineService(session=session, settings=settings, llm=MockLLMProvider())


@pytest.fixture()
def api_app(session_factory, settings: Settings):
    return create_app(
        settings=settings,
        session_factory=session_factory,
        llm_provider_factory=lambda _settings: MockLLMProvider(),
    )
