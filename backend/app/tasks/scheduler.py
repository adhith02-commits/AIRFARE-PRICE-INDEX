from __future__ import annotations

import logging
from datetime import date

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import get_settings
from app.database.session import SessionLocal
from app.index_engine.calculator import IndexCalculationEngine
from app.scrapers.collector import CollectionOrchestrator
from app.services.cleaner import DataCleaningService

logger = logging.getLogger("apix.scheduler")
settings = get_settings()

_scheduler: BackgroundScheduler | None = None


def scheduled_collection_job() -> None:
    """Periodic job collecting fares, cleaning quotes, and refreshing the national index."""
    db = SessionLocal()
    try:
        CollectionOrchestrator(db).run_collection(
            observation_date=date.today(),
            trigger_type="scheduled",
        )
        DataCleaningService(db).process_pending_quotes(reprocess_all=False)
        IndexCalculationEngine(db).recalculate_indices(notes="Scheduled periodic index refresh.")
    except Exception as exc:
        logger.exception("Scheduled collection failed: %s", exc)
    finally:
        db.close()


def start_scheduler() -> None:
    global _scheduler
    if not settings.enable_scheduler or _scheduler is not None:
        return
    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        scheduled_collection_job,
        "interval",
        minutes=settings.collection_interval_minutes,
        id="apix_periodic_collection",
        replace_existing=True,
    )
    _scheduler.start()


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None

