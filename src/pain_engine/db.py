from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from pain_engine.config import get_settings

Base = declarative_base()


def create_engine_from_url(database_url: str, echo: bool = False):
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, echo=echo, future=True, connect_args=connect_args)


def create_engine_from_settings(echo: bool = False):
    settings = get_settings()
    return create_engine_from_url(settings.database_url, echo=echo)


def get_session_factory():
    engine = create_engine_from_settings()
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_engine():
    settings = get_settings()
    return create_engine_from_url(settings.database_url, echo=False)


def init_db() -> None:
    from pain_engine import models  # noqa: F401

    Base.metadata.create_all(bind=get_engine())


def get_session() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
