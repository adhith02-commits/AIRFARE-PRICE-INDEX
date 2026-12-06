from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.index_engine.calculator import IndexCalculationEngine
from app.models.models import (
    Airline,
    Airport,
    AuditLog,
    BasePeriod,
    DataSource,
    MethodologyVersion,
    RawQuote,
    Role,
    Route,
    RouteWeight,
    ScraperJob,
    ScraperLog,
    SystemSetting,
    User,
)
from app.scrapers.adapters import SyntheticDemoAdapter
from app.services.cleaner import DataCleaningService

settings = get_settings()


AIRPORTS_SEED = [
    ("DEL", "Indira Gandhi International Airport", "Delhi", "Delhi NCT", "North", 28.5562, 77.1000, True),
    ("BOM", "Chhatrapati Shivaji Maharaj International Airport", "Mumbai", "Maharashtra", "West", 19.0896, 72.8656, True),
    ("BLR", "Kempegowda International Airport", "Bengaluru", "Karnataka", "South", 13.1986, 77.7066, True),
    ("CCU", "Netaji Subhas Chandra Bose International Airport", "Kolkata", "West Bengal", "East", 22.6547, 88.4467, True),
    ("MAA", "Chennai International Airport", "Chennai", "Tamil Nadu", "South", 12.9941, 80.1709, True),
    ("HYD", "Rajiv Gandhi International Airport", "Hyderabad", "Telangana", "South", 17.2403, 78.4294, True),
    ("GOI", "Goa International Airport (Dabolim)", "Goa", "Goa", "West", 15.3808, 73.8314, False),
    ("COK", "Cochin International Airport", "Kochi", "Kerala", "South", 10.1520, 76.4019, False),
    ("AMD", "Sardar Vallabhbhai Patel International Airport", "Ahmedabad", "Gujarat", "West", 23.0734, 72.6266, False),
    ("PNQ", "Pune Airport", "Pune", "Maharashtra", "West", 18.5821, 73.9197, False),
]

ROUTES_SEED = [
    ("DEL-BOM", "Delhi – Mumbai", "DEL", "BOM", 1148, "North – West", 7_200_000, 0.18),
    ("BOM-BLR", "Mumbai – Bengaluru", "BOM", "BLR", 842, "West – South", 5_100_000, 0.13),
    ("DEL-BLR", "Delhi – Bengaluru", "DEL", "BLR", 1740, "North – South", 5_400_000, 0.14),
    ("DEL-CCU", "Delhi – Kolkata", "DEL", "CCU", 1305, "North – East", 4_100_000, 0.10),
    ("BOM-MAA", "Mumbai – Chennai", "BOM", "MAA", 1033, "West – South", 3_600_000, 0.09),
    ("BLR-HYD", "Bengaluru – Hyderabad", "BLR", "HYD", 500, "South – South", 3_400_000, 0.08),
    ("DEL-HYD", "Delhi – Hyderabad", "DEL", "HYD", 1265, "North – South", 4_000_000, 0.10),
    ("MAA-CCU", "Chennai – Kolkata", "MAA", "CCU", 1366, "South – East", 2_500_000, 0.06),
    ("BOM-GOI", "Mumbai – Goa", "BOM", "GOI", 435, "West – West", 2_600_000, 0.06),
    ("DEL-COK", "Delhi – Kochi", "DEL", "COK", 2045, "North – South", 2_400_000, 0.06),
]

AIRLINES_SEED = [
    ("6E", "IndiGo", "LCC", 60.5, "https://www.goindigo.in"),
    ("AI", "Air India", "FSC", 14.5, "https://www.airindia.com"),
    ("IX", "Air India Express", "LCC", 9.8, "https://www.airindiaexpress.com"),
    ("QP", "Akasa Air", "LCC", 5.2, "https://www.akasaair.com"),
    ("SG", "SpiceJet", "LCC", 4.5, "https://www.spicejet.com"),
]

SOURCES_SEED = [
    (
        "SYNTHETIC_DEMO_FEED",
        "APIx Reproducible Synthetic Feed",
        "synthetic_demo",
        "SyntheticDemoAdapter",
        "internal://synthetic-generator",
        True,
        True,
        "operational_synthetic",
        "internal_synthetic",
        60,
        "APIx Reproducible Synthetic Demonstration Dataset (Clearly Labelled)",
        "healthy",
    ),
    (
        "INDIGO_PORTAL",
        "IndiGo (6E) Direct Portal Adapter",
        "airline_portal",
        "IndiGoAdapter",
        "pending://api.goindigo.in/v1/fares",
        True,
        False,
        "pending_live_permission",
        "respected",
        10,
        "IndiGo Public Portal (Pending Authorized API Credentials)",
        "standby",
    ),
    (
        "AIRINDIA_PORTAL",
        "Air India (AI) Official Portal Adapter",
        "airline_portal",
        "AirIndiaAdapter",
        "pending://api.airindia.com/v1/fares",
        True,
        False,
        "pending_live_permission",
        "respected",
        10,
        "Air India Official Portal (Pending Authorized API Credentials)",
        "standby",
    ),
    (
        "AIX_PORTAL",
        "Air India Express (IX) Portal Adapter",
        "airline_portal",
        "AirIndiaExpressAdapter",
        "pending://api.airindiaexpress.com/v1/fares",
        True,
        False,
        "pending_live_permission",
        "respected",
        10,
        "Air India Express Portal (Pending Authorized API Credentials)",
        "standby",
    ),
    (
        "AKASA_PORTAL",
        "Akasa Air (QP) Portal Adapter",
        "airline_portal",
        "AkasaAirAdapter",
        "pending://api.akasaair.com/v1/fares",
        True,
        False,
        "pending_live_permission",
        "respected",
        10,
        "Akasa Air Direct Feed (Pending Partner Integration)",
        "standby",
    ),
    (
        "SPICEJET_PORTAL",
        "SpiceJet (SG) Portal Adapter",
        "airline_portal",
        "SpiceJetAdapter",
        "pending://api.spicejet.com/v1/fares",
        True,
        False,
        "pending_live_permission",
        "respected",
        10,
        "SpiceJet Public Tariff Adapter (Pending Partner Integration)",
        "standby",
    ),
    (
        "OFFICIAL_AIRLINE_FEED",
        "DGCA / Official Airline Tariff Feed",
        "official_api",
        "OfficialAirlinePortalAdapter",
        "pending://aviation-tariff-gateway.gov.in/v1/fares",
        True,
        False,
        "pending_live_permission",
        "respected",
        20,
        "Official Aviation Tariff Exchange (Pending MoCA / DGCA Endpoint)",
        "standby",
    ),
    (
        "PERMITTED_OTA_AGGREGATOR",
        "Permitted OTA Meta-Search Adapter",
        "ota",
        "PermittedOtaAdapter",
        "pending://ota-partner-api.example.in/v1/search",
        True,
        False,
        "pending_live_permission",
        "respected",
        12,
        "Permitted OTA Partner Feed (Pending Affiliate API Token)",
        "standby",
    ),
]


def seed_initial_database(db: Session, days_history: int = 35) -> None:
    """Idempotently populate reference entities, dev users, and reproducible sample observations."""
    if db.query(Role).count() == 0:
        db.add_all([
            Role(
                name="admin",
                display_name="Chief Administrator",
                description="Full administrative access to routes, sources, users, index config, and audit logs.",
                permissions={"all": True},
            ),
            Role(
                name="analyst",
                display_name="Economic Statistician / Analyst",
                description="Review outliers, recalculate indices, export datasets, and inspect analytics.",
                permissions={"review_data": True, "recalculate_index": True, "export": True},
            ),
            Role(
                name="viewer",
                display_name="Public Research Viewer",
                description="Read-only access to approved public indices and reports.",
                permissions={"read_public": True},
            ),
        ])
        db.flush()

    if db.query(User).count() == 0:
        admin_role = db.query(Role).filter(Role.name == "admin").first()
        analyst_role = db.query(Role).filter(Role.name == "analyst").first()
        db.add_all([
            User(
                email=settings.dev_admin_email,
                full_name="Dr. Aarav Sharma (Admin)",
                organization="MoSPI — Price Statistics Division (Demo)",
                password_hash=hash_password(settings.dev_admin_password),
                role_id=admin_role.id,
                is_active=True,
            ),
            User(
                email=settings.dev_analyst_email,
                full_name="Meera Nair (Senior Analyst)",
                organization="APIx Research Cell (Binary Beasts)",
                password_hash=hash_password(settings.dev_analyst_password),
                role_id=analyst_role.id,
                is_active=True,
            ),
        ])
        db.flush()

    if db.query(Airport).count() == 0:
        for iata, name, city, state, region, lat, lon, hub in AIRPORTS_SEED:
            db.add(
                Airport(
                    iata_code=iata,
                    name=name,
                    city=city,
                    state=state,
                    region=region,
                    latitude=lat,
                    longitude=lon,
                    is_major_hub=hub,
                )
            )
        db.flush()

    if db.query(Route).count() == 0:
        airports = {a.iata_code: a for a in db.query(Airport).all()}
        eff_date = date.today() - timedelta(days=days_history + 5)
        for r_code, r_name, orig, dest, dist, reg_pair, pax, weight in ROUTES_SEED:
            route = Route(
                route_code=r_code,
                name=r_name,
                origin_airport_id=airports[orig].id,
                destination_airport_id=airports[dest].id,
                distance_km=dist,
                region_pair=reg_pair,
                annual_passengers_est=pax,
                booking_windows_json=["1-3", "4-7", "8-14", "15-30", "31-60"],
                is_active=True,
            )
            db.add(route)
            db.flush()
            db.add(
                RouteWeight(
                    route_id=route.id,
                    weight=weight,
                    passenger_share_basis="DGCA Domestic City-Pair Passenger Share Proxy",
                    effective_from=eff_date,
                    is_active=True,
                )
            )
        db.flush()

    if db.query(Airline).count() == 0:
        for iata, name, c_type, share, url in AIRLINES_SEED:
            db.add(
                Airline(
                    iata_code=iata,
                    name=name,
                    carrier_type=c_type,
                    market_share_pct=share,
                    official_portal_url=url,
                    is_active=True,
                )
            )
        db.flush()

    if db.query(DataSource).count() == 0:
        for (
            code, name, s_type, adapter_cls, url, enabled, syn_only,
            integ_status, robots, rpm, attr, health
        ) in SOURCES_SEED:
            db.add(
                DataSource(
                    code=code,
                    name=name,
                    source_type=s_type,
                    adapter_class=adapter_cls,
                    base_url=url,
                    is_enabled=enabled,
                    is_synthetic_only=syn_only,
                    integration_status=integ_status,
                    robots_txt_policy=robots,
                    rate_limit_rpm=rpm,
                    attribution_text=attr,
                    health_status=health,
                )
            )
        db.flush()

    today = date.today()
    base_start = today - timedelta(days=days_history - 1)
    base_end = base_start + timedelta(days=6)

    if db.query(BasePeriod).count() == 0:
        db.add(
            BasePeriod(
                code="2026-BASE-W1",
                label="Initial 7-Day Comparable Basket Baseline",
                start_date=base_start,
                end_date=base_end,
                base_index_value=100.0,
                is_active=True,
            )
        )
        db.flush()

    if db.query(MethodologyVersion).count() == 0:
        db.add_all([
            MethodologyVersion(
                version_code="v1.0-arithmetic",
                name="Route-Weighted Arithmetic Laspeyres-Style Index",
                aggregation_method="weighted_arithmetic",
                outlier_method="iqr_2.2_and_z3",
                missing_data_policy="carry_forward_then_renormalize",
                description="Primary experimental APIx specification: Σ(w_i × (P_i,t / P_i,0) × 100) across standardized booking windows.",
                is_active=True,
            ),
            MethodologyVersion(
                version_code="v1.1-geometric",
                name="Route-Weighted Geometric (Jevons) Research Index",
                aggregation_method="weighted_geometric",
                outlier_method="iqr_2.2_and_z3",
                missing_data_policy="carry_forward_then_renormalize",
                description="Alternative geometric mean aggregation Π(R_i,t ^ w_i) mitigating upper-tail price dispersion.",
                is_active=False,
            ),
        ])
        db.flush()

    if db.query(SystemSetting).count() == 0:
        db.add_all([
            SystemSetting(
                key="synthetic_demo_mode",
                value=str(settings.synthetic_demo_mode).lower(),
                description="When true, uses clearly labelled reproducible synthetic observations.",
            ),
            SystemSetting(
                key="collection_interval_minutes",
                value=str(settings.collection_interval_minutes),
                description="Scheduled collection cadence in minutes.",
            ),
            SystemSetting(
                key="respect_robots_txt",
                value=str(settings.respect_robots_txt).lower(),
                description="Enforce robots.txt compliance before external fetches.",
            ),
        ])
        db.flush()

    db.commit()

    if db.query(RawQuote).count() == 0 and settings.synthetic_demo_mode:
        syn_src = db.query(DataSource).filter(DataSource.code == "SYNTHETIC_DEMO_FEED").first()
        routes = db.query(Route).filter(Route.is_active.is_(True)).all()
        airlines = {a.iata_code: a for a in db.query(Airline).filter(Airline.is_active.is_(True)).all()}
        adapter = SyntheticDemoAdapter()

        now_utc = datetime.now(timezone.utc)
        job = ScraperJob(
            job_uuid=str(uuid.uuid4()),
            source_id=syn_src.id,
            trigger_type="scheduled",
            mode="synthetic_demo",
            status="completed",
            total_routes=len(routes),
            started_at=now_utc,
            finished_at=now_utc,
        )
        db.add(job)
        db.flush()

        raw_batch = []
        for offset in range(days_history - 1, -1, -1):
            obs_d = today - timedelta(days=offset)
            for route in routes:
                dtos = adapter.collect_route_quotes(
                    route_code=route.route_code,
                    origin_iata=route.origin_airport.iata_code,
                    dest_iata=route.destination_airport.iata_code,
                    distance_km=route.distance_km,
                    observation_date=obs_d,
                    booking_windows=route.booking_windows_json or ["1-3", "4-7", "8-14", "15-30", "31-60"],
                    airlines=list(airlines.keys()),
                )
                for dto in dtos:
                    al = airlines.get(dto.airline_code)
                    if not al:
                        continue
                    raw_batch.append(
                        RawQuote(
                            job_id=job.id,
                            source_id=syn_src.id,
                            route_id=route.id,
                            airline_id=al.id,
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
                            dedup_hash=dto.compute_dedup_hash(syn_src.code, route.route_code),
                            is_synthetic=True,
                            processing_status="pending",
                            raw_payload=dto.raw_payload,
                        )
                    )

        db.add_all(raw_batch)
        job.quotes_collected = len(raw_batch)
        syn_src.last_success_at = now_utc
        syn_src.avg_response_ms = 14.2
        syn_src.health_status = "healthy"
        db.add(
            ScraperLog(
                job_id=job.id,
                source_id=syn_src.id,
                route_code="ALL",
                level="INFO",
                http_status=200,
                latency_ms=14.2,
                message=f"Seeded {len(raw_batch)} reproducible synthetic observations across {days_history} days.",
            )
        )
        db.commit()

        DataCleaningService(db).process_pending_quotes(reprocess_all=False)
        IndexCalculationEngine(db).recalculate_indices(
            notes="Initial seeded reproducible synthetic index calculation (SIH26056 demonstration)."
        )

        db.add(
            AuditLog(
                actor_email="system",
                action="SEED_DEMONSTRATION_DATA",
                entity_type="system",
                entity_id="initial",
                details={"days_history": days_history, "quotes_seeded": len(raw_batch), "synthetic_demo_mode": True},
            )
        )
        db.commit()
