from __future__ import annotations

import time
import uuid
from datetime import date, datetime, timezone
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import (
    Airline,
    DataSource,
    RawQuote,
    Route,
    ScraperJob,
    ScraperLog,
)
from app.scrapers.adapters import ADAPTER_REGISTRY, SyntheticDemoAdapter
from app.scrapers.base import RobotsDisallowedError, SourceBlockedError

settings = get_settings()


class CollectionOrchestrator:
    """Schedules, executes, logs, and recovers compliant airfare data collection runs."""

    def __init__(self, db: Session):
        self.db = db

    def run_collection(
        self,
        observation_date: Optional[date] = None,
        source_code: Optional[str] = None,
        trigger_type: str = "manual",
        use_synthetic_demo: Optional[bool] = None,
    ) -> Dict:
        target_date = observation_date or date.today()
        synthetic_mode = settings.synthetic_demo_mode if use_synthetic_demo is None else use_synthetic_demo

        sources_q = self.db.query(DataSource).filter(DataSource.is_enabled.is_(True))
        if source_code:
            sources_q = sources_q.filter(DataSource.code == source_code)
        sources = sources_q.all()

        routes = self.db.query(Route).filter(Route.is_active.is_(True)).all()
        airlines = self.db.query(Airline).filter(Airline.is_active.is_(True)).all()
        airline_by_code = {a.iata_code: a for a in airlines}

        jobs_summary: List[Dict] = []

        for src in sources:
            # Skip live-only sources during pure synthetic runs unless explicitly targeted
            if not src.is_synthetic_only and synthetic_mode and source_code is None:
                continue
            if src.is_synthetic_only and not synthetic_mode and source_code is None:
                continue

            adapter_cls = ADAPTER_REGISTRY.get(src.code)
            if not adapter_cls:
                continue

            job = ScraperJob(
                job_uuid=str(uuid.uuid4()),
                source_id=src.id,
                trigger_type=trigger_type,
                mode="synthetic_demo" if src.is_synthetic_only else "live",
                status="running",
                total_routes=len(routes),
                started_at=datetime.now(timezone.utc),
            )
            self.db.add(job)
            self.db.flush()

            adapter = adapter_cls(
                timeout_seconds=settings.request_timeout_seconds,
                max_retries=settings.max_retry_attempts,
                respect_robots=settings.respect_robots_txt,
            )

            collected_count = 0
            failed_count = 0
            latencies: List[float] = []
            had_block = False

            for route in routes:
                t0 = time.perf_counter()
                try:
                    dtos = adapter.collect_route_quotes(
                        route_code=route.route_code,
                        origin_iata=route.origin_airport.iata_code,
                        dest_iata=route.destination_airport.iata_code,
                        distance_km=route.distance_km,
                        observation_date=target_date,
                        booking_windows=route.booking_windows_json or ["1-3", "4-7", "8-14", "15-30", "31-60"],
                        airlines=list(airline_by_code.keys()),
                    )
                    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
                    latencies.append(elapsed_ms)

                    for dto in dtos:
                        airline_obj = airline_by_code.get(dto.airline_code)
                        if not airline_obj:
                            continue
                        rq = RawQuote(
                            job_id=job.id,
                            source_id=src.id,
                            route_id=route.id,
                            airline_id=airline_obj.id,
                            observation_timestamp=dto.observation_timestamp,
                            observation_date=dto.observation_date,
                            departure_date=dto.departure_date,
                            lead_days=dto.lead_days,
                            booking_window=dto.booking_window,
                            flight_number=dto.flight_number,
                            cabin_class="Economy",
                            currency=dto.currency,
                            base_fare=dto.base_fare,
                            taxes=dto.taxes,
                            airline_charges=dto.airline_charges,
                            other_mandatory_fees=dto.other_mandatory_fees,
                            total_fare=dto.total_fare,
                            dedup_hash=dto.compute_dedup_hash(src.code, route.route_code),
                            is_synthetic=dto.is_synthetic,
                            processing_status="pending",
                            raw_payload=dto.raw_payload,
                        )
                        self.db.add(rq)
                        collected_count += 1

                    self.db.add(
                        ScraperLog(
                            job_id=job.id,
                            source_id=src.id,
                            route_code=route.route_code,
                            level="INFO",
                            http_status=200,
                            latency_ms=elapsed_ms,
                            message=f"Collected {len(dtos)} quotes for {route.route_code} ({target_date}).",
                        )
                    )
                except (SourceBlockedError, RobotsDisallowedError) as exc:
                    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
                    failed_count += 1
                    had_block = True
                    self.db.add(
                        ScraperLog(
                            job_id=job.id,
                            source_id=src.id,
                            route_code=route.route_code,
                            level="WARNING",
                            http_status=403,
                            latency_ms=elapsed_ms,
                            message=str(exc),
                        )
                    )
                    # Stop querying blocked source per compliance policy
                    break
                except Exception as exc:
                    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
                    failed_count += 1
                    self.db.add(
                        ScraperLog(
                            job_id=job.id,
                            source_id=src.id,
                            route_code=route.route_code,
                            level="ERROR",
                            latency_ms=elapsed_ms,
                            message=f"Collection error on {route.route_code}: {exc}",
                        )
                    )

            job.quotes_collected = collected_count
            job.quotes_failed = failed_count
            job.finished_at = datetime.now(timezone.utc)
            if had_block and collected_count == 0:
                job.status = "failed"
                job.error_summary = "Halted per compliance policy (blocked or awaiting partner credentials)."
                src.health_status = "standby" if "pending" in src.base_url else "blocked"
                src.integration_status = "pending_live_permission" if "pending" in src.base_url else "blocked_by_target"
            elif failed_count > 0 and collected_count > 0:
                job.status = "partial"
                src.health_status = "degraded"
            elif collected_count > 0:
                job.status = "completed"
                src.last_success_at = datetime.now(timezone.utc)
                src.health_status = "healthy"
                src.integration_status = "operational_synthetic" if src.is_synthetic_only else "operational_live"
            else:
                job.status = "failed"
                src.health_status = "degraded"

            if latencies:
                src.avg_response_ms = round(sum(latencies) / len(latencies), 2)
            total_ops = max(1, collected_count + failed_count)
            src.error_rate_pct = round((failed_count / total_ops) * 100.0, 2)
            src.availability_pct = round(max(0.0, 100.0 - src.error_rate_pct), 2)

            self.db.flush()
            jobs_summary.append(
                {
                    "job_uuid": job.job_uuid,
                    "source_code": src.code,
                    "status": job.status,
                    "quotes_collected": collected_count,
                    "quotes_failed": failed_count,
                    "observation_date": target_date.isoformat(),
                }
            )

        self.db.commit()
        return {"observation_date": target_date.isoformat(), "jobs": jobs_summary}

    def recover_failed_jobs(self) -> Dict:
        """Retry recent failed synthetic/recoverable jobs cleanly."""
        failed_jobs = (
            self.db.query(ScraperJob)
            .filter(ScraperJob.status == "failed", ScraperJob.retry_count < 2)
            .order_by(ScraperJob.started_at.desc())
            .limit(5)
            .all()
        )
        recovered = []
        for fj in failed_jobs:
            fj.retry_count += 1
            if fj.source and fj.source.is_synthetic_only:
                res = self.run_collection(
                    observation_date=date.today(),
                    source_code=fj.source.code,
                    trigger_type="recovery",
                    use_synthetic_demo=True,
                )
                recovered.append({"previous_job": fj.job_uuid, "recovery": res})
        self.db.commit()
        return {"attempted": len(failed_jobs), "recovered": recovered}

