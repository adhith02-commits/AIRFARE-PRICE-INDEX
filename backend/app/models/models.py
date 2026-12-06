from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    permissions: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    users: Mapped[list["User"]] = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    organization: Mapped[str] = mapped_column(String(160), default="MoSPI / APIx Research", nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    role: Mapped["Role"] = relationship("Role", back_populates="users")
    sessions: Mapped[list["UserSession"]] = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    jti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    ip_address: Mapped[str] = mapped_column(String(64), default="127.0.0.1", nullable=False)
    user_agent: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="sessions")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Airport(Base):
    __tablename__ = "airports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    iata_code: Mapped[str] = mapped_column(String(3), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    state: Mapped[str] = mapped_column(String(80), nullable=False)
    region: Mapped[str] = mapped_column(String(40), nullable=False)  # North, South, West, East, Central
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    is_major_hub: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Route(Base):
    __tablename__ = "routes"
    __table_args__ = (
        UniqueConstraint("origin_airport_id", "destination_airport_id", name="uq_route_origin_dest"),
        CheckConstraint("origin_airport_id != destination_airport_id", name="ck_route_distinct_airports"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    route_code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False, index=True)  # e.g., DEL-BOM
    name: Mapped[str] = mapped_column(String(120), nullable=False)  # e.g., Delhi - Mumbai
    origin_airport_id: Mapped[int] = mapped_column(ForeignKey("airports.id", ondelete="RESTRICT"), nullable=False)
    destination_airport_id: Mapped[int] = mapped_column(ForeignKey("airports.id", ondelete="RESTRICT"), nullable=False)
    distance_km: Mapped[int] = mapped_column(Integer, nullable=False)
    region_pair: Mapped[str] = mapped_column(String(64), nullable=False)
    annual_passengers_est: Mapped[int] = mapped_column(Integer, default=1_000_000, nullable=False)
    booking_windows_json: Mapped[list] = mapped_column(
        JSON,
        default=lambda: ["1-3", "4-7", "8-14", "15-30", "31-60"],
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    origin_airport: Mapped["Airport"] = relationship("Airport", foreign_keys=[origin_airport_id])
    destination_airport: Mapped["Airport"] = relationship("Airport", foreign_keys=[destination_airport_id])
    weights: Mapped[list["RouteWeight"]] = relationship("RouteWeight", back_populates="route", cascade="all, delete-orphan")


class Airline(Base):
    __tablename__ = "airlines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    iata_code: Mapped[str] = mapped_column(String(4), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    carrier_type: Mapped[str] = mapped_column(String(32), default="LCC", nullable=False)  # FSC / LCC
    market_share_pct: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    official_portal_url: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)  # airline_portal | ota | official_api | synthetic_demo
    adapter_class: Mapped[str] = mapped_column(String(100), nullable=False)
    base_url: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_synthetic_only: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    integration_status: Mapped[str] = mapped_column(
        String(40), default="pending_live_permission", nullable=False
    )  # operational_synthetic | pending_live_permission | operational_live | blocked_by_target | disabled
    robots_txt_policy: Mapped[str] = mapped_column(String(64), default="respected", nullable=False)
    rate_limit_rpm: Mapped[int] = mapped_column(Integer, default=12, nullable=False)
    schedule_cron: Mapped[str] = mapped_column(String(64), default="0 */6 * * *", nullable=False)
    attribution_text: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    last_success_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    avg_response_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    error_rate_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    availability_pct: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    health_status: Mapped[str] = mapped_column(String(32), default="standby", nullable=False)  # healthy | degraded | blocked | standby
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ScraperJob(Base):
    __tablename__ = "scraper_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_uuid: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    source_id: Mapped[Optional[int]] = mapped_column(ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True)
    trigger_type: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)  # scheduled | manual | recovery
    mode: Mapped[str] = mapped_column(String(32), default="synthetic_demo", nullable=False)  # synthetic_demo | live
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False, index=True)  # queued | running | completed | partial | failed
    total_routes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quotes_collected: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quotes_failed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    source: Mapped[Optional["DataSource"]] = relationship("DataSource")
    logs: Mapped[list["ScraperLog"]] = relationship("ScraperLog", back_populates="job", cascade="all, delete-orphan")


class ScraperLog(Base):
    __tablename__ = "scraper_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("scraper_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    source_id: Mapped[Optional[int]] = mapped_column(ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True)
    route_code: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    level: Mapped[str] = mapped_column(String(16), default="INFO", nullable=False)  # INFO | WARNING | ERROR
    http_status: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    job: Mapped["ScraperJob"] = relationship("ScraperJob", back_populates="logs")


class RawQuote(Base):
    __tablename__ = "raw_quotes"
    __table_args__ = (
        Index("ix_raw_quotes_obs_route_win", "observation_date", "route_id", "booking_window"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[Optional[int]] = mapped_column(ForeignKey("scraper_jobs.id", ondelete="SET NULL"), nullable=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False, index=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id", ondelete="RESTRICT"), nullable=False, index=True)
    airline_id: Mapped[int] = mapped_column(ForeignKey("airlines.id", ondelete="RESTRICT"), nullable=False, index=True)
    observation_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    observation_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    departure_date: Mapped[date] = mapped_column(Date, nullable=False)
    lead_days: Mapped[int] = mapped_column(Integer, nullable=False)
    booking_window: Mapped[str] = mapped_column(String(16), nullable=False, index=True)  # 1-3, 4-7, 8-14, 15-30, 31-60
    flight_number: Mapped[str] = mapped_column(String(16), nullable=False)
    cabin_class: Mapped[str] = mapped_column(String(24), default="Economy", nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    base_fare: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    taxes: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    airline_charges: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    other_mandatory_fees: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_fare: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    dedup_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    processing_status: Mapped[str] = mapped_column(
        String(24), default="pending", nullable=False, index=True
    )  # pending | cleaned | excluded
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    source: Mapped["DataSource"] = relationship("DataSource")
    route: Mapped["Route"] = relationship("Route")
    airline: Mapped["Airline"] = relationship("Airline")


class CleanedQuote(Base):
    __tablename__ = "cleaned_quotes"
    __table_args__ = (
        Index("ix_cleaned_quotes_obs_route_win", "observation_date", "route_id", "booking_window"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    raw_quote_id: Mapped[int] = mapped_column(ForeignKey("raw_quotes.id", ondelete="CASCADE"), unique=True, nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False, index=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id", ondelete="RESTRICT"), nullable=False, index=True)
    airline_id: Mapped[int] = mapped_column(ForeignKey("airlines.id", ondelete="RESTRICT"), nullable=False, index=True)
    observation_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    observation_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    departure_date: Mapped[date] = mapped_column(Date, nullable=False)
    lead_days: Mapped[int] = mapped_column(Integer, nullable=False)
    booking_window: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    flight_number: Mapped[str] = mapped_column(String(16), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    base_fare: Mapped[float] = mapped_column(Float, nullable=False)
    taxes: Mapped[float] = mapped_column(Float, nullable=False)
    airline_charges: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    other_mandatory_fees: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_fare: Mapped[float] = mapped_column(Float, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    approved_override: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    cleaned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    source: Mapped["DataSource"] = relationship("DataSource")
    route: Mapped["Route"] = relationship("Route")
    airline: Mapped["Airline"] = relationship("Airline")


class ExcludedQuote(Base):
    __tablename__ = "excluded_quotes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    raw_quote_id: Mapped[int] = mapped_column(ForeignKey("raw_quotes.id", ondelete="CASCADE"), unique=True, nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id", ondelete="RESTRICT"), nullable=False)
    observation_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    exclusion_reason: Mapped[str] = mapped_column(String(64), nullable=False, index=True)  # duplicate | invalid_fare | outlier_iqr | outlier_zscore | missing_field | currency_mismatch | manual_reject
    details: Mapped[str] = mapped_column(Text, nullable=False)
    z_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    review_status: Mapped[str] = mapped_column(String(24), default="flagged", nullable=False)  # flagged | approved_override | confirmed_rejected
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    excluded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    raw_quote: Mapped["RawQuote"] = relationship("RawQuote")
    route: Mapped["Route"] = relationship("Route")
    source: Mapped["DataSource"] = relationship("DataSource")


class RouteWeight(Base):
    __tablename__ = "route_weights"
    __table_args__ = (
        CheckConstraint("weight >= 0.0 AND weight <= 1.0", name="ck_route_weight_bounds"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    passenger_share_basis: Mapped[str] = mapped_column(String(120), default="DGCA Domestic City-Pair Proxy", nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    route: Mapped["Route"] = relationship("Route", back_populates="weights")


class BasePeriod(Base):
    __tablename__ = "base_periods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)  # e.g., 2026-BASE-01
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    base_index_value: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class MethodologyVersion(Base):
    __tablename__ = "methodology_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)  # e.g., v1.0-arithmetic
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    aggregation_method: Mapped[str] = mapped_column(String(32), default="weighted_arithmetic", nullable=False)  # weighted_arithmetic | weighted_geometric
    outlier_method: Mapped[str] = mapped_column(String(32), default="iqr_1.5_and_z3", nullable=False)
    missing_data_policy: Mapped[str] = mapped_column(String(64), default="carry_forward_then_renormalize", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class RouteIndex(Base):
    __tablename__ = "route_indices"
    __table_args__ = (
        UniqueConstraint("index_date", "route_id", "methodology_version_id", name="uq_route_index_date_ver"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    index_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True)
    methodology_version_id: Mapped[int] = mapped_column(ForeignKey("methodology_versions.id", ondelete="RESTRICT"), nullable=False)
    base_period_id: Mapped[int] = mapped_column(ForeignKey("base_periods.id", ondelete="RESTRICT"), nullable=False)
    route_weight: Mapped[float] = mapped_column(Float, nullable=False)
    current_comparable_fare: Mapped[float] = mapped_column(Float, nullable=False)
    base_comparable_fare: Mapped[float] = mapped_column(Float, nullable=False)
    current_base_fare_only: Mapped[float] = mapped_column(Float, nullable=False)
    base_fare_only_baseline: Mapped[float] = mapped_column(Float, nullable=False)
    index_tax_inclusive: Mapped[float] = mapped_column(Float, nullable=False)
    index_tax_exclusive: Mapped[float] = mapped_column(Float, nullable=False)
    avg_total_fare: Mapped[float] = mapped_column(Float, nullable=False)
    avg_base_fare: Mapped[float] = mapped_column(Float, nullable=False)
    avg_taxes: Mapped[float] = mapped_column(Float, nullable=False)
    min_fare: Mapped[float] = mapped_column(Float, nullable=False)
    max_fare: Mapped[float] = mapped_column(Float, nullable=False)
    observation_count: Mapped[int] = mapped_column(Integer, nullable=False)
    imputed_from_prior: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    route: Mapped["Route"] = relationship("Route")


class NationalIndex(Base):
    __tablename__ = "national_indices"
    __table_args__ = (
        UniqueConstraint("index_date", "methodology_version_id", name="uq_national_index_date_ver"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    index_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    methodology_version_id: Mapped[int] = mapped_column(ForeignKey("methodology_versions.id", ondelete="RESTRICT"), nullable=False)
    base_period_id: Mapped[int] = mapped_column(ForeignKey("base_periods.id", ondelete="RESTRICT"), nullable=False)
    index_arithmetic_inclusive: Mapped[float] = mapped_column(Float, nullable=False)
    index_arithmetic_exclusive: Mapped[float] = mapped_column(Float, nullable=False)
    index_geometric_inclusive: Mapped[float] = mapped_column(Float, nullable=False)
    index_geometric_exclusive: Mapped[float] = mapped_column(Float, nullable=False)
    daily_change_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    weekly_change_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    monthly_change_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    yoy_change_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    routes_covered: Mapped[int] = mapped_column(Integer, nullable=False)
    total_observations: Mapped[int] = mapped_column(Integer, nullable=False)
    data_quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    methodology_version: Mapped["MethodologyVersion"] = relationship("MethodologyVersion")
    base_period: Mapped["BasePeriod"] = relationship("BasePeriod")


class CalculationLog(Base):
    __tablename__ = "calculation_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    methodology_version_id: Mapped[int] = mapped_column(ForeignKey("methodology_versions.id", ondelete="RESTRICT"), nullable=False)
    base_period_id: Mapped[int] = mapped_column(ForeignKey("base_periods.id", ondelete="RESTRICT"), nullable=False)
    triggered_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    dates_computed: Mapped[int] = mapped_column(Integer, nullable=False)
    weight_sum_verified: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="success", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_email: Mapped[str] = mapped_column(String(160), default="system", nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    ip_address: Mapped[str] = mapped_column(String(64), default="127.0.0.1", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class ContactInquiry(Base):
    __tablename__ = "contact_inquiries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(160), nullable=False)
    organization: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    subject: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

