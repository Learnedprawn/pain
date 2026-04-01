from __future__ import annotations

from datetime import date

import typer

from pain_engine.config import get_settings
from pain_engine.db import get_session_factory, init_db
from pain_engine.llm.providers import build_llm_provider
from pain_engine.service import PipelineService
from pain_engine.sources.reddit import RedditSource

app = typer.Typer(add_completion=False, no_args_is_help=True)


def with_service() -> PipelineService:
    settings = get_settings()
    session = get_session_factory()()
    provider = build_llm_provider(settings)
    return PipelineService(session=session, settings=settings, llm=provider)


@app.command("init-db")
def init_db_command() -> None:
    init_db()
    typer.echo("Database initialized.")


@app.command("ingest-reddit")
def ingest_reddit() -> None:
    service = with_service()
    try:
        items = RedditSource(get_settings()).fetch()
        inserted = service.ingest_items(items)
        typer.echo(f"Ingested {inserted} new Reddit records.")
    finally:
        service.session.close()


@app.command("process-filter")
def process_filter() -> None:
    service = with_service()
    try:
        updated = service.run_filter_stage()
        typer.echo(f"Filtered {updated} records.")
    finally:
        service.session.close()


@app.command("process-extract")
def process_extract() -> None:
    service = with_service()
    try:
        inserted = service.run_extraction_stage()
        typer.echo(f"Extracted {inserted} candidate problems.")
    finally:
        service.session.close()


@app.command("process-cluster")
def process_cluster() -> None:
    service = with_service()
    try:
        clustered = service.run_clustering_stage()
        typer.echo(f"Built {clustered} problem clusters.")
    finally:
        service.session.close()


@app.command("process-rank")
def process_rank(snapshot_date: date = typer.Option(default_factory=date.today, formats=["%Y-%m-%d"])) -> None:
    service = with_service()
    try:
        ranked = service.run_ranking_stage(snapshot_date=snapshot_date)
        typer.echo(f"Ranked {ranked} clusters for {snapshot_date.isoformat()}.")
    finally:
        service.session.close()


@app.command("run-daily")
def run_daily() -> None:
    init_db()
    service = with_service()
    try:
        run = service.create_run("daily")
        items = RedditSource(get_settings()).fetch()
        details = service.run_daily(items)
        service.finalize_run(run, "completed", details)
        typer.echo(details)
    except Exception as exc:
        if "run" in locals():
            service.finalize_run(run, "failed", {"error": str(exc)})
        raise
    finally:
        service.session.close()
