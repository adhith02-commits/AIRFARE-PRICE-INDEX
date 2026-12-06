from __future__ import annotations

import json
from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.security import hash_password, require_roles
from app.database.session import get_db
from app.index_engine.calculator import IndexCalculationEngine
from app.models.models import (
    Airport,
    AuditLog,
    BasePeriod,
    CalculationLog,
    CleanedQuote,
    DataSource,
    ExcludedQuote,
    MethodologyVersion,
    NationalIndex,
    RawQuote,
    Role,
    Route,
    RouteWeight,
    ScraperJob,
    ScraperLog,
    SystemSetting,
    User,
    UserSession,
)
from app.schemas.schemas import (
    BasePeriodCreate,
    FlaggedReviewAction,
    IndexRecalculateRequest,
    RouteCreate,
    RouteUpdate,
    RouteWeightBatchUpdate,
    SourceToggleUpdate,
    SystemSettingsUpdate,
    UserCreate,
    UserRoleUpdate,
)
from app.scrapers.collector import CollectionOrchestrator
from app.services.cleaner import DataCleaningService

router = APIRouter(prefix="/admin", tags=["Administration Portal"])
settings = get_settings()


def _audit(db: Session, user: User, request: Request, action: str, entity_type: str, entity_id: str = "", details: dict | None = None):
    db.add(
        AuditLog(
            user_id=user.id,
            actor_email=user.email,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details or {},
            ip_address=request.client.host if request.client else "127.0.0.1",
        )
    )


@router.get("/overview")
def admin_overview(
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    total_raw = db.query(RawQuote).count()
    total_cleaned = db.query(CleanedQuote).count()
    total_excluded = db.query(ExcludedQuote).count()
    active_sources = db.query(DataSource).filter(DataSource.is_enabled.is_(True)).count()
    active_routes = db.query(Route).filter(Route.is_active.is_(True)).count()
    total_jobs = db.query(ScraperJob).count()
    failed_jobs = db.query(ScraperJob).filter(ScraperJob.status == "failed").count()
    success_jobs = db.query(ScraperJob).filter(ScraperJob.status == "completed").count()
    success_rate = round((success_jobs / total_jobs) * 100.0, 2) if total_jobs else 100.0
    latest_nat = db.query(NationalIndex).order_by(NationalIndex.index_date.desc()).first()

    return {
        "total_observations": total_raw,
        "cleaned_observations": total_cleaned,
        "excluded_observations": total_excluded,
        "active_sources": active_sources,
        "active_routes": active_routes,
        "total_jobs": total_jobs,
        "failed_jobs": failed_jobs,
        "collection_success_rate": success_rate,
        "data_quality_score": latest_nat.data_quality_score if latest_nat else 100.0,
        "latest_index": {
            "date": latest_nat.index_date.isoformat(),
            "value_inclusive": latest_nat.index_arithmetic_inclusive,
            "value_exclusive": latest_nat.index_arithmetic_exclusive,
            "calculated_at": latest_nat.calculated_at.isoformat(),
        }
        if latest_nat
        else None,
        "system_health": {
            "api": "healthy",
            "database": "connected",
            "scheduler": "active" if settings.enable_scheduler else "disabled",
            "synthetic_demo_mode": settings.synthetic_demo_mode,
        },
    }


# ---------- Route & Weight Management ----------


@router.post("/routes")
def create_route(
    payload: RouteCreate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    orig = db.query(Airport).filter(Airport.iata_code == payload.origin_iata.upper()).first()
    dest = db.query(Airport).filter(Airport.iata_code == payload.destination_iata.upper()).first()
    if not orig or not dest:
        raise HTTPException(status_code=400, detail="Origin or destination IATA airport code not found.")
    if orig.id == dest.id:
        raise HTTPException(status_code=400, detail="Origin and destination must be different airports.")

    route_code = f"{orig.iata_code}-{dest.iata_code}"
    if db.query(Route).filter(Route.route_code == route_code).first():
        raise HTTPException(status_code=409, detail=f"Route {route_code} already exists.")

    route = Route(
        route_code=route_code,
        name=f"{orig.city} – {dest.city}",
        origin_airport_id=orig.id,
        destination_airport_id=dest.id,
        distance_km=payload.distance_km,
        region_pair=f"{orig.region} – {dest.region}",
        annual_passengers_est=payload.annual_passengers_est,
        booking_windows_json=payload.booking_windows,
        is_active=True,
    )
    db.add(route)
    db.flush()
    db.add(
        RouteWeight(
            route_id=route.id,
            weight=payload.weight,
            effective_from=date.today(),
            is_active=True,
        )
    )
    _audit(db, current_user, request, "CREATE_ROUTE", "route", route_code, {"weight": payload.weight})
    db.commit()
    return {"id": route.id, "route_code": route.route_code, "name": route.name}


@router.patch("/routes/{route_id}")
def update_route(
    route_id: int,
    payload: RouteUpdate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    route = db.query(Route).filter(Route.id == route_id).first()
    if not route:
        raise HTTPException(status_code=404, detail="Route not found.")

    if payload.is_active is not None:
        route.is_active = payload.is_active
    if payload.annual_passengers_est is not None:
        route.annual_passengers_est = payload.annual_passengers_est
    if payload.booking_windows is not None:
        route.booking_windows_json = payload.booking_windows
    if payload.weight is not None:
        db.query(RouteWeight).filter(RouteWeight.route_id == route.id).update({"is_active": False})
        db.add(
            RouteWeight(
                route_id=route.id,
                weight=payload.weight,
                effective_from=date.today(),
                is_active=True,
            )
        )

    _audit(db, current_user, request, "UPDATE_ROUTE", "route", route.route_code, payload.model_dump(exclude_none=True))
    db.commit()
    return {"id": route.id, "route_code": route.route_code, "is_active": route.is_active}


@router.delete("/routes/{route_id}")
def deactivate_route(
    route_id: int,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    route = db.query(Route).filter(Route.id == route_id).first()
    if not route:
        raise HTTPException(status_code=404, detail="Route not found.")
    route.is_active = False
    _audit(db, current_user, request, "DEACTIVATE_ROUTE", "route", route.route_code)
    db.commit()
    return {"status": "deactivated", "route_code": route.route_code}


@router.put("/weights")
def update_route_weights_batch(
    payload: RouteWeightBatchUpdate,
    request: Request,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    total_w = sum(item.weight for item in payload.weights)
    if abs(total_w - 1.0) > 0.005:
        raise HTTPException(
            status_code=400,
            detail=f"Active route weights must sum to 1.0 (received {total_w:.4f}).",
        )
    for item in payload.weights:
        db.query(RouteWeight).filter(RouteWeight.route_id == item.route_id).update({"is_active": False})
        db.add(
            RouteWeight(
                route_id=item.route_id,
                weight=round(item.weight, 6),
                effective_from=date.today(),
                is_active=True,
            )
        )
    _audit(db, current_user, request, "UPDATE_WEIGHTS_BATCH", "route_weights", "batch", {"sum": round(total_w, 6)})
    db.commit()
    return {"status": "updated", "weight_sum": round(total_w, 6)}


# ---------- Source & Collection Management ----------


@router.post("/sources/{source_id}/toggle")
def toggle_source(
    source_id: int,
    payload: SourceToggleUpdate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    src = db.query(DataSource).filter(DataSource.id == source_id).first()
    if not src:
        raise HTTPException(status_code=404, detail="Data source not found.")
    src.is_enabled = payload.is_enabled
    if payload.schedule_cron:
        src.schedule_cron = payload.schedule_cron
    if not payload.is_enabled:
        src.health_status = "disabled"
    else:
        src.health_status = "healthy" if src.is_synthetic_only else "standby"
    _audit(db, current_user, request, "TOGGLE_SOURCE", "data_source", src.code, payload.model_dump())
    db.commit()
    return {"id": src.id, "code": src.code, "is_enabled": src.is_enabled, "health_status": src.health_status}


@router.post("/collection/trigger")
def trigger_manual_collection(
    request: Request,
    source_code: Optional[str] = None,
    observation_date: Optional[date] = None,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    orch = CollectionOrchestrator(db)
    col_res = orch.run_collection(
        observation_date=observation_date or date.today(),
        source_code=source_code,
        trigger_type="manual",
    )
    clean_res = DataCleaningService(db).process_pending_quotes(reprocess_all=False)
    idx_res = IndexCalculationEngine(db).recalculate_indices(
        triggered_by_id=current_user.id,
        notes="Post-manual-collection recalculation.",
    )
    _audit(db, current_user, request, "MANUAL_COLLECTION_TRIGGER", "scraper_job", source_code or "all", col_res)
    db.commit()
    return {"collection": col_res, "cleaning": clean_res, "index_update": idx_res}


@router.post("/collection/recover")
def recover_failed_collections(
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    res = CollectionOrchestrator(db).recover_failed_jobs()
    _audit(db, current_user, request, "RECOVER_FAILED_JOBS", "scraper_job", "recovery", res)
    db.commit()
    return res


@router.get("/jobs")
def list_scraper_jobs(
    limit: int = Query(25, ge=1, le=100),
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    jobs = (
        db.query(ScraperJob)
        .options(joinedload(ScraperJob.source))
        .order_by(ScraperJob.started_at.desc())
        .limit(limit)
        .all()
    )
    return {
        "items": [
            {
                "id": j.id,
                "job_uuid": j.job_uuid,
                "source_code": j.source.code if j.source else "unknown",
                "trigger_type": j.trigger_type,
                "mode": j.mode,
                "status": j.status,
                "total_routes": j.total_routes,
                "quotes_collected": j.quotes_collected,
                "quotes_failed": j.quotes_failed,
                "started_at": j.started_at.isoformat(),
                "finished_at": j.finished_at.isoformat() if j.finished_at else None,
                "error_summary": j.error_summary,
            }
            for j in jobs
        ]
    }


@router.get("/logs")
def list_scraper_logs(
    level: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    q = db.query(ScraperLog)
    if level:
        q = q.filter(ScraperLog.level == level.upper())
    logs = q.order_by(ScraperLog.created_at.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": l.id,
                "job_id": l.job_id,
                "route_code": l.route_code,
                "level": l.level,
                "http_status": l.http_status,
                "latency_ms": l.latency_ms,
                "message": l.message,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }


# ---------- Data & Outlier Review ----------


@router.get("/quotes/raw")
def browse_raw_quotes(
    route_code: Optional[str] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    q = db.query(RawQuote).options(
        joinedload(RawQuote.route),
        joinedload(RawQuote.airline),
        joinedload(RawQuote.source),
    )
    if route_code:
        q = q.join(Route, RawQuote.route_id == Route.id).filter(Route.route_code == route_code.upper())
    if status:
        q = q.filter(RawQuote.processing_status == status)
    total = q.count()
    rows = q.order_by(RawQuote.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": r.id,
                "observation_date": r.observation_date.isoformat(),
                "route_code": r.route.route_code if r.route else "",
                "airline_code": r.airline.iata_code if r.airline else "",
                "source_code": r.source.code if r.source else "",
                "flight_number": r.flight_number,
                "booking_window": r.booking_window,
                "base_fare": r.base_fare,
                "taxes": r.taxes,
                "total_fare": r.total_fare,
                "processing_status": r.processing_status,
                "is_synthetic": r.is_synthetic,
            }
            for r in rows
        ],
    }


@router.get("/quotes/excluded")
def list_excluded_quotes(
    review_status: Optional[str] = None,
    reason: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    q = db.query(ExcludedQuote).options(
        joinedload(ExcludedQuote.raw_quote),
        joinedload(ExcludedQuote.route),
        joinedload(ExcludedQuote.source),
    )
    if review_status:
        q = q.filter(ExcludedQuote.review_status == review_status)
    if reason:
        q = q.filter(ExcludedQuote.exclusion_reason == reason)
    total = q.count()
    rows = q.order_by(ExcludedQuote.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": ex.id,
                "raw_quote_id": ex.raw_quote_id,
                "observation_date": ex.observation_date.isoformat(),
                "route_code": ex.route.route_code if ex.route else "",
                "source_code": ex.source.code if ex.source else "",
                "exclusion_reason": ex.exclusion_reason,
                "details": ex.details,
                "z_score": ex.z_score,
                "review_status": ex.review_status,
                "total_fare": ex.raw_quote.total_fare if ex.raw_quote else None,
                "flight_number": ex.raw_quote.flight_number if ex.raw_quote else "",
            }
            for ex in rows
        ],
    }


@router.post("/quotes/excluded/{excluded_id}/review")
def review_excluded_quote(
    excluded_id: int,
    payload: FlaggedReviewAction,
    request: Request,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    try:
        res = DataCleaningService(db).review_excluded_quote(
            excluded_id=excluded_id,
            decision=payload.decision,
            reviewer_id=current_user.id,
            notes=payload.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _audit(db, current_user, request, "REVIEW_EXCLUDED_QUOTE", "excluded_quote", str(excluded_id), payload.model_dump())
    db.commit()
    return res


@router.post("/data/reprocess")
def reprocess_pipeline(
    request: Request,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    clean_res = DataCleaningService(db).process_pending_quotes(reprocess_all=True)
    idx_res = IndexCalculationEngine(db).recalculate_indices(
        triggered_by_id=current_user.id,
        notes="Full pipeline reprocessing requested by administrator.",
    )
    _audit(db, current_user, request, "REPROCESS_DATA_PIPELINE", "system", "all", clean_res)
    db.commit()
    return {"cleaning": clean_res, "index_recalculation": idx_res}


# ---------- Index & Methodology Management ----------


@router.post("/index/recalculate")
def recalculate_indices(
    payload: IndexRecalculateRequest,
    request: Request,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    res = IndexCalculationEngine(db).recalculate_indices(
        start_date=payload.start_date,
        end_date=payload.end_date,
        methodology_version_code=payload.methodology_version_code,
        base_period_code=payload.base_period_code,
        triggered_by_id=current_user.id,
        notes="Admin index recalculation.",
    )
    _audit(db, current_user, request, "RECALCULATE_INDICES", "national_index", "recalc", res)
    db.commit()
    return res


@router.post("/base-periods")
def create_base_period(
    payload: BasePeriodCreate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="End date must be on or after start date.")
    if db.query(BasePeriod).filter(BasePeriod.code == payload.code).first():
        raise HTTPException(status_code=409, detail="Base period code already exists.")
    if payload.activate:
        db.query(BasePeriod).update({"is_active": False})
    bp = BasePeriod(
        code=payload.code,
        label=payload.label,
        start_date=payload.start_date,
        end_date=payload.end_date,
        base_index_value=100.0,
        is_active=payload.activate,
    )
    db.add(bp)
    _audit(db, current_user, request, "CREATE_BASE_PERIOD", "base_period", payload.code)
    db.commit()
    return {"id": bp.id, "code": bp.code, "is_active": bp.is_active}


@router.post("/methodology/{version_code}/activate")
def activate_methodology_version(
    version_code: str,
    request: Request,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    mv = db.query(MethodologyVersion).filter(MethodologyVersion.version_code == version_code).first()
    if not mv:
        raise HTTPException(status_code=404, detail="Methodology version not found.")
    db.query(MethodologyVersion).update({"is_active": False})
    mv.is_active = True
    db.flush()
    res = IndexCalculationEngine(db).recalculate_indices(
        methodology_version_code=mv.version_code,
        triggered_by_id=current_user.id,
        notes=f"Switched active methodology to {mv.version_code}.",
    )
    _audit(db, current_user, request, "ACTIVATE_METHODOLOGY", "methodology_version", version_code)
    db.commit()
    return {"active_methodology": mv.version_code, "recalculation": res}


@router.get("/calculation-logs")
def get_calculation_logs(
    limit: int = Query(25, ge=1, le=100),
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    logs = db.query(CalculationLog).order_by(CalculationLog.created_at.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": l.id,
                "start_date": l.start_date.isoformat(),
                "end_date": l.end_date.isoformat(),
                "dates_computed": l.dates_computed,
                "weight_sum_verified": l.weight_sum_verified,
                "status": l.status,
                "notes": l.notes,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }


# ---------- User, Session, Audit & System Management ----------


@router.get("/users")
def list_users(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).options(joinedload(User.role)).order_by(User.id.asc()).all()
    return {
        "items": [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "organization": u.organization,
                "role": u.role.name,
                "is_active": u.is_active,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            }
            for u in users
        ]
    }


@router.post("/users")
def create_user(
    payload: UserCreate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered.")
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role name.")
    u = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        organization=payload.organization,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=True,
    )
    db.add(u)
    db.flush()
    _audit(db, current_user, request, "CREATE_USER", "user", str(u.id), {"email": u.email, "role": role.name})
    db.commit()
    return {"id": u.id, "email": u.email, "role": role.name}


@router.patch("/users/{user_id}")
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found.")
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role.")
    u.role_id = role.id
    if payload.is_active is not None:
        u.is_active = payload.is_active
    _audit(db, current_user, request, "UPDATE_USER_ROLE", "user", str(u.id), payload.model_dump(exclude_none=True))
    db.commit()
    return {"id": u.id, "role": role.name, "is_active": u.is_active}


@router.get("/sessions")
def list_sessions(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(UserSession)
        .options(joinedload(UserSession.user))
        .order_by(UserSession.created_at.desc())
        .limit(40)
        .all()
    )
    return {
        "items": [
            {
                "id": s.id,
                "user_email": s.user.email if s.user else "",
                "ip_address": s.ip_address,
                "is_revoked": s.is_revoked,
                "created_at": s.created_at.isoformat(),
                "expires_at": s.expires_at.isoformat(),
            }
            for s in sessions
        ]
    }


@router.post("/sessions/{session_id}/revoke")
def revoke_session(
    session_id: int,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    s = db.query(UserSession).filter(UserSession.id == session_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Session not found.")
    s.is_revoked = True
    _audit(db, current_user, request, "REVOKE_SESSION", "user_session", str(session_id))
    db.commit()
    return {"status": "revoked", "session_id": session_id}


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": l.id,
                "actor_email": l.actor_email,
                "action": l.action,
                "entity_type": l.entity_type,
                "entity_id": l.entity_id,
                "details": l.details,
                "ip_address": l.ip_address,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }


@router.get("/settings")
def get_system_settings(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(SystemSetting).all()
    return {"items": [{"key": r.key, "value": r.value, "description": r.description} for r in rows]}


@router.patch("/settings")
def update_system_settings(
    payload: SystemSettingsUpdate,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    updates = payload.model_dump(exclude_none=True)
    for k, v in updates.items():
        row = db.query(SystemSetting).filter(SystemSetting.key == k).first()
        val_str = str(v).lower() if isinstance(v, bool) else str(v)
        if row:
            row.value = val_str
        else:
            db.add(SystemSetting(key=k, value=val_str))
    _audit(db, current_user, request, "UPDATE_SYSTEM_SETTINGS", "system_settings", "config", updates)
    db.commit()
    return {"status": "updated", "updated_keys": list(updates.keys())}


@router.get("/backup-export")
def export_backup_snapshot(
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    """Export core index, routes, and weight configuration snapshot for disaster recovery."""
    nat = db.query(NationalIndex).order_by(NationalIndex.index_date.asc()).all()
    routes = db.query(Route).all()
    weights = db.query(RouteWeight).filter(RouteWeight.is_active.is_(True)).all()

    snapshot = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "routes": [{"id": r.id, "route_code": r.route_code, "name": r.name, "is_active": r.is_active} for r in routes],
        "weights": [{"route_id": w.route_id, "weight": w.weight} for w in weights],
        "national_indices": [
            {
                "date": n.index_date.isoformat(),
                "arithmetic_inclusive": n.index_arithmetic_inclusive,
                "arithmetic_exclusive": n.index_arithmetic_exclusive,
                "geometric_inclusive": n.index_geometric_inclusive,
            }
            for n in nat
        ],
    }
    _audit(db, current_user, request, "EXPORT_BACKUP_SNAPSHOT", "system", "snapshot")
    db.commit()
    return Response(
        content=json.dumps(snapshot, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="apix_backup_snapshot.json"'},
    )

