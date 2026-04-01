from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from pain_engine.config import get_settings
from pain_engine.db import get_session_factory, init_db
from pain_engine.llm.providers import build_llm_provider
from pain_engine.service import PipelineService
from pain_engine.sources.reddit import RedditSource


def run_daily_job() -> dict:
    settings = get_settings()
    init_db()
    session = get_session_factory()()
    try:
        service = PipelineService(session=session, settings=settings, llm=build_llm_provider(settings))
        run = service.create_run("daily")
        try:
            items = RedditSource(settings).fetch()
            details = service.run_daily(items)
        except Exception as exc:
            service.finalize_run(run, "failed", {"error": str(exc)})
            raise
        service.finalize_run(run, "completed", details)
        return details
    finally:
        session.close()


def build_scheduler() -> BackgroundScheduler:
    settings = get_settings()
    scheduler = BackgroundScheduler()
    scheduler.add_job(run_daily_job, CronTrigger.from_crontab(settings.daily_cron), id="daily-pipeline", replace_existing=True)
    return scheduler
