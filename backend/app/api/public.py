from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, text
from sqlalchemy.orm import Session, joinedload

from app.analytics.engine import AnalyticsEngine
from app.core.config import get_settings
from app.database.session import get_db
from app.index_engine.calculator import IndexCalculationEngine
from app.models.models import (
    Airline,
    Airport,
    BasePeriod,
    CleanedQuote,
    ContactInquiry,
    DataSource,
    MethodologyVersion,
    NationalIndex,
    Route,
    RouteIndex,
    RouteWeight,
    SystemSetting,
)
from app.schemas.schemas import ContactCreate
from app.services.reports import ReportGenerationService

router = APIRouter(tags=["Public API v1"])
settings = get_settings()


def _resolve_route(db: Session, route_identifier: str) -> Route:
    q = db.query(Route).options(
        joinedload(Route.origin_airport),
        joinedload(Route.destination_airport),
    )
    if route_identifier.isdigit():
        route = q.filter(Route.id == int(route_identifier)).first()
    else:
        route = q.filter(Route.route_code == route_identifier.upper()).first()
    if not route:
        raise HTTPException(status_code=404, detail=f"Route '{route_identifier}' is not currently monitored by APIx.")
    return route


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Verify database connectivity, active data sources, and service readiness."""
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    active_sources = db.query(DataSource).filter(DataSource.is_enabled.is_(True)).count()
    active_routes = db.query(Route).filter(Route.is_active.is_(True)).count()
    latest = db.query(NationalIndex).order_by(NationalIndex.index_date.desc()).first()

    return {
        "status": "healthy" if db_ok else "degraded",
        "service": "APIx Backend",
        "version": settings.app_version,
        "database": "connected" if db_ok else "error",
        "active_sources": active_sources,
        "active_routes": active_routes,
        "latest_index_date": latest.index_date.isoformat() if latest else None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/index/latest")
def get_latest_index(db: Session = Depends(get_db)):
    """Return latest national airfare price index snapshot and metadata."""
    engine = IndexCalculationEngine(db)
    methodology = engine.get_active_methodology()
    latest = (
        db.query(NationalIndex)
        .options(joinedload(NationalIndex.base_period), joinedload(NationalIndex.methodology_version))
        .filter(NationalIndex.methodology_version_id == methodology.id)
        .order_by(NationalIndex.index_date.desc())
        .first()
    )
    if not latest:
        raise HTTPException(status_code=404, detail="No computed national index data available yet.")

    active_sources = db.query(DataSource).filter(DataSource.is_enabled.is_(True)).count()
    last_collection = db.query(func.max(DataSource.last_success_at)).scalar()
    syn_setting = db.query(SystemSetting).filter(SystemSetting.key == "synthetic_demo_mode").first()
    syn_mode = (syn_setting.value.lower() == "true") if syn_setting else settings.synthetic_demo_mode

    yoy_status = (
        "Available (>= 365 days)"
        if latest.yoy_change_pct is not None
        else "Insufficient historical coverage (< 365 days)"
    )

    return {
        "index_date": latest.index_date.isoformat(),
        "base_period_code": latest.base_period.code,
        "base_period_label": latest.base_period.label,
        "base_index_value": latest.base_period.base_index_value,
        "methodology_version": latest.methodology_version.version_code,
        "aggregation_method": latest.methodology_version.aggregation_method,
        "index_arithmetic_inclusive": latest.index_arithmetic_inclusive,
        "index_arithmetic_exclusive": latest.index_arithmetic_exclusive,
        "index_geometric_inclusive": latest.index_geometric_inclusive,
        "index_geometric_exclusive": latest.index_geometric_exclusive,
        "primary_index": (
            latest.index_geometric_inclusive
            if methodology.aggregation_method == "weighted_geometric"
            else latest.index_arithmetic_inclusive
        ),
        "daily_change_pct": latest.daily_change_pct,
        "weekly_change_pct": latest.weekly_change_pct,
        "monthly_change_pct": latest.monthly_change_pct,
        "yoy_change_pct": latest.yoy_change_pct,
        "yoy_status": yoy_status,
        "routes_covered": latest.routes_covered,
        "total_observations": db.query(CleanedQuote).count(),
        "latest_day_observations": latest.total_observations,
        "active_sources_count": active_sources,
        "last_collection_at": last_collection.isoformat() if last_collection else None,
        "data_quality_score": latest.data_quality_score,
        "synthetic_demo_mode": syn_mode or latest.is_synthetic,
        "disclaimer": (
            "Experimental APIx prototype for Smart India Hackathon 2026 (SIH26056). "
            "Distinct from official MoSPI CPI releases."
        ),
    }


@router.get("/index/history")
def get_index_history(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=365),
    sort_dir: str = Query("asc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
):
    """Return historical national index series with pagination and date filtering."""
    engine = IndexCalculationEngine(db)
    methodology = engine.get_active_methodology()
    q = db.query(NationalIndex).filter(NationalIndex.methodology_version_id == methodology.id)
    if start_date:
        q = q.filter(NationalIndex.index_date >= start_date)
    if end_date:
        q = q.filter(NationalIndex.index_date <= end_date)

    total = q.count()
    order_col = NationalIndex.index_date.asc() if sort_dir == "asc" else NationalIndex.index_date.desc()
    rows = q.order_by(order_col).offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "methodology_version": methodology.version_code,
        "items": [
            {
                "index_date": r.index_date.isoformat(),
                "index_arithmetic_inclusive": r.index_arithmetic_inclusive,
                "index_arithmetic_exclusive": r.index_arithmetic_exclusive,
                "index_geometric_inclusive": r.index_geometric_inclusive,
                "index_geometric_exclusive": r.index_geometric_exclusive,
                "daily_change_pct": r.daily_change_pct,
                "weekly_change_pct": r.weekly_change_pct,
                "monthly_change_pct": r.monthly_change_pct,
                "routes_covered": r.routes_covered,
                "total_observations": r.total_observations,
                "data_quality_score": r.data_quality_score,
                "is_synthetic": r.is_synthetic,
            }
            for r in rows
        ],
    }


@router.get("/index/daily")
def get_daily_index(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Return most recent N daily index movements."""
    engine = IndexCalculationEngine(db)
    methodology = engine.get_active_methodology()
    rows = (
        db.query(NationalIndex)
        .filter(NationalIndex.methodology_version_id == methodology.id)
        .order_by(NationalIndex.index_date.desc())
        .limit(days)
        .all()
    )
    rows = list(reversed(rows))
    return {
        "count": len(rows),
        "items": [
            {
                "date": r.index_date.isoformat(),
                "index_inclusive": r.index_arithmetic_inclusive,
                "index_exclusive": r.index_arithmetic_exclusive,
                "geometric_inclusive": r.index_geometric_inclusive,
                "daily_change_pct": r.daily_change_pct,
                "observations": r.total_observations,
                "quality_score": r.data_quality_score,
                "is_synthetic": r.is_synthetic,
            }
            for r in rows
        ],
    }


@router.get("/index/monthly")
def get_monthly_index(db: Session = Depends(get_db)):
    """Aggregate daily national indices into monthly averages and month-over-month changes."""
    engine = IndexCalculationEngine(db)
    methodology = engine.get_active_methodology()
    rows = (
        db.query(NationalIndex)
        .filter(NationalIndex.methodology_version_id == methodology.id)
        .order_by(NationalIndex.index_date.asc())
        .all()
    )
    buckets = {}
    for r in rows:
        m = r.index_date.strftime("%Y-%m")
        buckets.setdefault(m, []).append(r)

    monthly_items = []
    prev_avg = None
    for m in sorted(buckets.keys()):
        grp = buckets[m]
        avg_inc = float(np.mean([x.index_arithmetic_inclusive for x in grp]))
        avg_exc = float(np.mean([x.index_arithmetic_exclusive for x in grp]))
        avg_geom = float(np.mean([x.index_geometric_inclusive for x in grp]))
        mom = round(((avg_inc - prev_avg) / prev_avg) * 100.0, 2) if prev_avg else None
        prev_avg = avg_inc
        monthly_items.append(
            {
                "month": m,
                "avg_index_inclusive": round(avg_inc, 2),
                "avg_index_exclusive": round(avg_exc, 2),
                "avg_geometric_inclusive": round(avg_geom, 2),
                "mom_change_pct": mom,
                "days_observed": len(grp),
                "total_observations": sum(x.total_observations for x in grp),
            }
        )
    return {"count": len(monthly_items), "items": monthly_items}


@router.get("/airports")
def list_airports(db: Session = Depends(get_db)):
    airports = db.query(Airport).order_by(Airport.iata_code.asc()).all()
    return {
        "items": [
            {
                "id": a.id,
                "iata_code": a.iata_code,
                "name": a.name,
                "city": a.city,
                "state": a.state,
                "region": a.region,
                "latitude": a.latitude,
                "longitude": a.longitude,
                "is_major_hub": a.is_major_hub,
            }
            for a in airports
        ]
    }


@router.get("/routes")
def list_routes(
    search: Optional[str] = None,
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    active_only: bool = True,
    sort_by: str = Query("weight", pattern="^(weight|index|fare|code)$"),
    sort_dir: str = Query("desc", pattern="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """List monitored city-pair routes with latest indices, fare stats, and weights."""
    q = db.query(Route).options(
        joinedload(Route.origin_airport),
        joinedload(Route.destination_airport),
        joinedload(Route.weights),
    )
    if active_only:
        q = q.filter(Route.is_active.is_(True))
    routes = q.all()

    engine = IndexCalculationEngine(db)
    methodology = engine.get_active_methodology()
    latest_date = (
        db.query(func.max(RouteIndex.index_date))
        .filter(RouteIndex.methodology_version_id == methodology.id)
        .scalar()
    )
    latest_ri_map = {}
    if latest_date:
        ri_rows = (
            db.query(RouteIndex)
            .filter(
                RouteIndex.index_date == latest_date,
                RouteIndex.methodology_version_id == methodology.id,
            )
            .all()
        )
        latest_ri_map = {ri.route_id: ri for ri in ri_rows}

    # Route volatility from cleaned quotes
    all_route_fares = db.query(CleanedQuote.route_id, CleanedQuote.total_fare).all()
    fares_by_route = {}
    for rid, fare in all_route_fares:
        fares_by_route.setdefault(rid, []).append(fare)

    items = []
    for r in routes:
        if origin and r.origin_airport.iata_code != origin.upper():
            continue
        if destination and r.destination_airport.iata_code != destination.upper():
            continue
        if search:
            s_low = search.lower()
            hay = f"{r.route_code} {r.name} {r.origin_airport.city} {r.destination_airport.city}".lower()
            if s_low not in hay:
                continue

        active_weights = [w for w in r.weights if w.is_active]
        weight_val = active_weights[-1].weight if active_weights else 0.0
        ri = latest_ri_map.get(r.id)
        r_fares = fares_by_route.get(r.id, [])
        cv = round((float(np.std(r_fares)) / float(np.mean(r_fares))) * 100.0, 2) if r_fares else None

        items.append(
            {
                "id": r.id,
                "route_code": r.route_code,
                "name": r.name,
                "origin": {
                    "id": r.origin_airport.id,
                    "iata_code": r.origin_airport.iata_code,
                    "name": r.origin_airport.name,
                    "city": r.origin_airport.city,
                    "state": r.origin_airport.state,
                    "region": r.origin_airport.region,
                    "latitude": r.origin_airport.latitude,
                    "longitude": r.origin_airport.longitude,
                },
                "destination": {
                    "id": r.destination_airport.id,
                    "iata_code": r.destination_airport.iata_code,
                    "name": r.destination_airport.name,
                    "city": r.destination_airport.city,
                    "state": r.destination_airport.state,
                    "region": r.destination_airport.region,
                    "latitude": r.destination_airport.latitude,
                    "longitude": r.destination_airport.longitude,
                },
                "distance_km": r.distance_km,
                "region_pair": r.region_pair,
                "annual_passengers_est": r.annual_passengers_est,
                "weight": round(weight_val, 4),
                "is_active": r.is_active,
                "booking_windows": r.booking_windows_json,
                "latest_index_inclusive": ri.index_tax_inclusive if ri else None,
                "latest_index_exclusive": ri.index_tax_exclusive if ri else None,
                "avg_total_fare": ri.avg_total_fare if ri else None,
                "avg_base_fare": ri.avg_base_fare if ri else None,
                "avg_taxes": ri.avg_taxes if ri else None,
                "min_fare": ri.min_fare if ri else None,
                "max_fare": ri.max_fare if ri else None,
                "volatility_cv": cv,
                "observation_count": len(r_fares),
                "is_synthetic": ri.is_synthetic if ri else True,
            }
        )

    reverse = sort_dir == "desc"
    if sort_by == "weight":
        items.sort(key=lambda x: x["weight"], reverse=reverse)
    elif sort_by == "index":
        items.sort(key=lambda x: x["latest_index_inclusive"] or 0.0, reverse=reverse)
    elif sort_by == "fare":
        items.sort(key=lambda x: x["avg_total_fare"] or 0.0, reverse=reverse)
    else:
        items.sort(key=lambda x: x["route_code"], reverse=reverse)

    total = len(items)
    paged = items[(page - 1) * page_size : page * page_size]
    return {"total": total, "page": page, "page_size": page_size, "items": paged}


@router.get("/routes/{route_id}")
def get_route_detail(route_id: str, db: Session = Depends(get_db)):
    """Detailed route intelligence: airline comparison, booking-window curve, source breakdown, and stats."""
    route = _resolve_route(db, route_id)
    quotes = (
        db.query(CleanedQuote)
        .options(joinedload(CleanedQuote.airline), joinedload(CleanedQuote.source))
        .filter(CleanedQuote.route_id == route.id)
        .all()
    )
    active_w = (
        db.query(RouteWeight)
        .filter(RouteWeight.route_id == route.id, RouteWeight.is_active.is_(True))
        .order_by(RouteWeight.id.desc())
        .first()
    )
    latest_ri = (
        db.query(RouteIndex)
        .filter(RouteIndex.route_id == route.id)
        .order_by(RouteIndex.index_date.desc())
        .first()
    )

    airline_map = {}
    window_map = {}
    source_map = {}
    for q in quotes:
        al = q.airline.iata_code
        airline_map.setdefault(al, {"airline_code": al, "airline_name": q.airline.name, "totals": [], "bases": [], "taxes": []})
        airline_map[al]["totals"].append(q.total_fare)
        airline_map[al]["bases"].append(q.base_fare)
        airline_map[al]["taxes"].append(q.taxes)

        bw = q.booking_window
        window_map.setdefault(bw, []).append(q)

        sc = q.source.code
        source_map.setdefault(sc, {"source_code": sc, "source_name": q.source.name, "totals": [], "is_synthetic": q.is_synthetic})
        source_map[sc]["totals"].append(q.total_fare)

    airlines_out = [
        {
            "airline_code": k,
            "airline_name": v["airline_name"],
            "avg_total_fare": round(float(np.mean(v["totals"])), 2),
            "avg_base_fare": round(float(np.mean(v["bases"])), 2),
            "avg_taxes": round(float(np.mean(v["taxes"])), 2),
            "min_fare": round(float(np.min(v["totals"])), 2),
            "max_fare": round(float(np.max(v["totals"])), 2),
            "observations": len(v["totals"]),
        }
        for k, v in airline_map.items()
    ]
    airlines_out.sort(key=lambda x: x["avg_total_fare"])

    windows_out = []
    for bw in ["1-3", "4-7", "8-14", "15-30", "31-60"]:
        w_quotes = window_map.get(bw, [])
        if w_quotes:
            windows_out.append(
                {
                    "booking_window": bw,
                    "avg_total_fare": round(float(np.mean([x.total_fare for x in w_quotes])), 2),
                    "avg_base_fare": round(float(np.mean([x.base_fare for x in w_quotes])), 2),
                    "avg_taxes": round(float(np.mean([x.taxes for x in w_quotes])), 2),
                    "observations": len(w_quotes),
                }
            )

    sources_out = [
        {
            "source_code": k,
            "source_name": v["source_name"],
            "avg_total_fare": round(float(np.mean(v["totals"])), 2),
            "observations": len(v["totals"]),
            "is_synthetic": v["is_synthetic"],
        }
        for k, v in source_map.items()
    ]

    totals_all = [q.total_fare for q in quotes]
    cv = round((float(np.std(totals_all)) / float(np.mean(totals_all))) * 100.0, 2) if totals_all else None

    return {
        "id": route.id,
        "route_code": route.route_code,
        "name": route.name,
        "origin": {
            "iata_code": route.origin_airport.iata_code,
            "city": route.origin_airport.city,
            "name": route.origin_airport.name,
            "latitude": route.origin_airport.latitude,
            "longitude": route.origin_airport.longitude,
        },
        "destination": {
            "iata_code": route.destination_airport.iata_code,
            "city": route.destination_airport.city,
            "name": route.destination_airport.name,
            "latitude": route.destination_airport.latitude,
            "longitude": route.destination_airport.longitude,
        },
        "distance_km": route.distance_km,
        "region_pair": route.region_pair,
        "weight": active_w.weight if active_w else 0.0,
        "is_active": route.is_active,
        "latest_index_inclusive": latest_ri.index_tax_inclusive if latest_ri else None,
        "latest_index_exclusive": latest_ri.index_tax_exclusive if latest_ri else None,
        "summary": {
            "avg_total_fare": round(float(np.mean(totals_all)), 2) if totals_all else None,
            "avg_base_fare": round(float(np.mean([q.base_fare for q in quotes])), 2) if quotes else None,
            "avg_taxes": round(float(np.mean([q.taxes for q in quotes])), 2) if quotes else None,
            "min_fare": round(float(np.min(totals_all)), 2) if totals_all else None,
            "max_fare": round(float(np.max(totals_all)), 2) if totals_all else None,
            "volatility_cv": cv,
            "observation_count": len(quotes),
            "data_availability": "Available (Synthetic Demo)" if quotes else "No observations collected",
        },
        "airline_comparison": airlines_out,
        "booking_window_analysis": windows_out,
        "source_comparison": sources_out,
    }


@router.get("/routes/{route_id}/history")
def get_route_history(
    route_id: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    route = _resolve_route(db, route_id)
    engine = IndexCalculationEngine(db)
    methodology = engine.get_active_methodology()
    q = db.query(RouteIndex).filter(
        RouteIndex.route_id == route.id,
        RouteIndex.methodology_version_id == methodology.id,
    )
    if start_date:
        q = q.filter(RouteIndex.index_date >= start_date)
    if end_date:
        q = q.filter(RouteIndex.index_date <= end_date)
    rows = q.order_by(RouteIndex.index_date.asc()).all()
    return {
        "route_code": route.route_code,
        "route_name": route.name,
        "count": len(rows),
        "items": [
            {
                "date": r.index_date.isoformat(),
                "index_tax_inclusive": r.index_tax_inclusive,
                "index_tax_exclusive": r.index_tax_exclusive,
                "avg_total_fare": r.avg_total_fare,
                "avg_base_fare": r.avg_base_fare,
                "avg_taxes": r.avg_taxes,
                "min_fare": r.min_fare,
                "max_fare": r.max_fare,
                "observations": r.observation_count,
                "imputed": r.imputed_from_prior,
            }
            for r in rows
        ],
    }


@router.get("/airlines")
def list_airlines(db: Session = Depends(get_db)):
    airlines = db.query(Airline).order_by(Airline.market_share_pct.desc()).all()
    analytics = AnalyticsEngine(db).compute_full_analytics()
    al_stats = {a["airline_code"]: a for a in analytics.get("airline_comparison", [])}
    return {
        "items": [
            {
                "id": a.id,
                "iata_code": a.iata_code,
                "name": a.name,
                "carrier_type": a.carrier_type,
                "market_share_pct": a.market_share_pct,
                "official_portal_url": a.official_portal_url,
                "is_active": a.is_active,
                "stats": al_stats.get(a.iata_code),
            }
            for a in airlines
        ]
    }


@router.get("/sources")
def list_sources(db: Session = Depends(get_db)):
    """Return all configured airline & OTA adapters with real operational status and compliance info."""
    sources = db.query(DataSource).order_by(DataSource.id.asc()).all()
    obs_counts = dict(
        db.query(CleanedQuote.source_id, func.count(CleanedQuote.id))
        .group_by(CleanedQuote.source_id)
        .all()
    )
    return {
        "items": [
            {
                "id": s.id,
                "code": s.code,
                "name": s.name,
                "source_type": s.source_type,
                "adapter_class": s.adapter_class,
                "is_enabled": s.is_enabled,
                "is_synthetic_only": s.is_synthetic_only,
                "integration_status": s.integration_status,
                "robots_txt_policy": s.robots_txt_policy,
                "rate_limit_rpm": s.rate_limit_rpm,
                "schedule_cron": s.schedule_cron,
                "attribution_text": s.attribution_text,
                "last_success_at": s.last_success_at.isoformat() if s.last_success_at else None,
                "observations_count": int(obs_counts.get(s.id, 0)),
                "avg_response_ms": s.avg_response_ms,
                "error_rate_pct": s.error_rate_pct,
                "availability_pct": s.availability_pct,
                "health_status": s.health_status,
            }
            for s in sources
        ]
    }


@router.get("/analytics")
def get_analytics(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    route_code: Optional[str] = None,
    airline_code: Optional[str] = None,
    source_code: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return AnalyticsEngine(db).compute_full_analytics(
        start_date=start_date,
        end_date=end_date,
        route_code=route_code.upper() if route_code else None,
        airline_code=airline_code.upper() if airline_code else None,
        source_code=source_code,
    )


@router.get("/data-quality")
def get_data_quality(db: Session = Depends(get_db)):
    return AnalyticsEngine(db).get_data_quality_summary()


@router.get("/methodology")
def get_methodology(db: Session = Depends(get_db)):
    """Return full methodology formulas, worked example, active weights, versions, and sensitivity analysis."""
    engine = IndexCalculationEngine(db)
    active_mv = engine.get_active_methodology()
    active_bp = engine.get_active_base_period()
    versions = db.query(MethodologyVersion).order_by(MethodologyVersion.id.asc()).all()
    base_periods = db.query(BasePeriod).order_by(BasePeriod.id.asc()).all()
    weights = engine.get_normalized_route_weights()
    routes = {r.id: r for r in db.query(Route).all()}
    sensitivity = engine.sensitivity_analysis()

    return {
        "disclaimer": (
            "APIx is an experimental high-frequency aviation price index prototype designed to complement "
            "and inform transportation CPI research. It is NOT an officially promulgated MoSPI Consumer Price Index."
        ),
        "active_methodology": {
            "version_code": active_mv.version_code,
            "name": active_mv.name,
            "aggregation_method": active_mv.aggregation_method,
            "outlier_method": active_mv.outlier_method,
            "missing_data_policy": active_mv.missing_data_policy,
            "description": active_mv.description,
        },
        "active_base_period": {
            "code": active_bp.code,
            "label": active_bp.label,
            "start_date": active_bp.start_date.isoformat(),
            "end_date": active_bp.end_date.isoformat(),
            "base_index_value": active_bp.base_index_value,
        },
        "formulas": [
            {
                "id": "route_index",
                "title": "Route-Level Price Relative Index",
                "formula": "Route Index_i,t = (Current Comparable Fare_i,t / Base Comparable Fare_i,0) × 100",
                "plain_language": (
                    "Compares today's booking-window-standardized average fare on route i against "
                    "the same route's average fare during the base period (indexed to 100.0)."
                ),
                "worked_example": (
                    "If Delhi–Mumbai comparable fare was ₹5,400 in the base period and ₹5,940 today, "
                    "Route Index = (5940 / 5400) × 100 = 110.00 (+10.0% increase)."
                ),
            },
            {
                "id": "national_arithmetic",
                "title": "National Route-Weighted Arithmetic Index",
                "formula": "National Index_t = Σ (Route Index_i,t × w_i), where Σ w_i = 1.0",
                "plain_language": (
                    "Aggregates all monitored route indices using passenger-traffic weights so busier "
                    "trunk corridors carry proportionate economic influence."
                ),
                "worked_example": (
                    "With DEL-BOM (w=0.18, idx=110) and BOM-BLR (w=0.13, idx=105), weighted contributions "
                    "sum across all active corridors whose weights total 1.00."
                ),
            },
            {
                "id": "national_geometric",
                "title": "Alternative Geometric (Jevons) Index",
                "formula": "Geometric Index_t = Π (Route Index_i,t ^ w_i)",
                "plain_language": (
                    "Uses weighted geometric aggregation, reducing sensitivity to extreme single-route price spikes "
                    "and satisfying time-reversal symmetry for methodological research."
                ),
                "worked_example": (
                    "Calculated in log-space as exp(Σ w_i × ln(Route Index_i,t))."
                ),
            },
        ],
        "booking_window_weights": {
            "1-3": 0.12,
            "4-7": 0.18,
            "8-14": 0.25,
            "15-30": 0.28,
            "31-60": 0.17,
        },
        "route_weights": [
            {
                "route_code": routes[rid].route_code,
                "route_name": routes[rid].name,
                "weight": round(w, 4),
            }
            for rid, w in weights.items()
            if rid in routes
        ],
        "weight_sum": round(sum(weights.values()), 6),
        "versions": [
            {
                "version_code": v.version_code,
                "name": v.name,
                "aggregation_method": v.aggregation_method,
                "is_active": v.is_active,
            }
            for v in versions
        ],
        "base_periods": [
            {
                "code": b.code,
                "label": b.label,
                "start_date": b.start_date.isoformat(),
                "end_date": b.end_date.isoformat(),
                "is_active": b.is_active,
            }
            for b in base_periods
        ],
        "sensitivity_analysis": sensitivity,
    }


@router.get("/reports/export")
def export_report(
    format: str = Query("csv", pattern="^(csv|xlsx|pdf)$"),
    db: Session = Depends(get_db),
):
    """Download formatted statistical reports in CSV, Excel (.xlsx), or PDF."""
    svc = ReportGenerationService(db)
    if format == "csv":
        content, filename = svc.generate_csv()
        media = "text/csv; charset=utf-8"
    elif format == "xlsx":
        content, filename = svc.generate_excel()
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        content, filename = svc.generate_pdf()
        media = "application/pdf"

    return Response(
        content=content,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/contact")
def submit_contact_inquiry(payload: ContactCreate, db: Session = Depends(get_db)):
    inquiry = ContactInquiry(
        name=payload.name.strip(),
        email=payload.email.lower(),
        organization=payload.organization.strip(),
        subject=payload.subject.strip(),
        message=payload.message.strip(),
    )
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)
    return {
        "id": inquiry.id,
        "status": "received",
        "message": "Thank you. Your inquiry has been logged for the APIx / Binary Beasts research team.",
    }

