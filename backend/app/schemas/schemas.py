from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserOut


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=8)
    new_password: str = Field(min_length=8)


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    organization: str = "MoSPI / APIx"
    password: str = Field(min_length=8)
    role_name: str = "analyst"


class UserRoleUpdate(BaseModel):
    role_name: str
    is_active: Optional[bool] = None


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    organization: str
    role: str
    is_active: bool
    last_login_at: Optional[datetime] = None


class AirportOut(BaseModel):
    id: int
    iata_code: str
    name: str
    city: str
    state: str
    region: str
    latitude: float
    longitude: float


class RouteCreate(BaseModel):
    origin_iata: str = Field(min_length=3, max_length=3)
    destination_iata: str = Field(min_length=3, max_length=3)
    distance_km: int = Field(gt=50, lt=5000)
    annual_passengers_est: int = Field(gt=1000)
    weight: float = Field(ge=0.0, le=1.0)
    booking_windows: List[str] = ["1-3", "4-7", "8-14", "15-30", "31-60"]


class RouteUpdate(BaseModel):
    is_active: Optional[bool] = None
    annual_passengers_est: Optional[int] = Field(default=None, gt=1000)
    booking_windows: Optional[List[str]] = None
    weight: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class RouteWeightBatchItem(BaseModel):
    route_id: int
    weight: float = Field(ge=0.0, le=1.0)


class RouteWeightBatchUpdate(BaseModel):
    weights: List[RouteWeightBatchItem]


class RouteSummaryOut(BaseModel):
    id: int
    route_code: str
    name: str
    origin: AirportOut
    destination: AirportOut
    distance_km: int
    region_pair: str
    weight: float
    is_active: bool
    booking_windows: List[str]
    latest_index_inclusive: Optional[float] = None
    latest_index_exclusive: Optional[float] = None
    avg_total_fare: Optional[float] = None
    avg_base_fare: Optional[float] = None
    avg_taxes: Optional[float] = None
    min_fare: Optional[float] = None
    max_fare: Optional[float] = None
    volatility_cv: Optional[float] = None
    observation_count: int = 0


class LatestIndexOut(BaseModel):
    index_date: date
    base_period_code: str
    base_period_label: str
    base_index_value: float
    methodology_version: str
    index_arithmetic_inclusive: float
    index_arithmetic_exclusive: float
    index_geometric_inclusive: float
    index_geometric_exclusive: float
    daily_change_pct: Optional[float]
    weekly_change_pct: Optional[float]
    monthly_change_pct: Optional[float]
    yoy_change_pct: Optional[float]
    yoy_status: str
    routes_covered: int
    total_observations: int
    active_sources_count: int
    last_collection_at: Optional[datetime]
    data_quality_score: float
    synthetic_demo_mode: bool
    disclaimer: str


class IndexRecalculateRequest(BaseModel):
    methodology_version_code: Optional[str] = None
    base_period_code: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class BasePeriodCreate(BaseModel):
    code: str = Field(min_length=3, max_length=32)
    label: str = Field(min_length=3, max_length=100)
    start_date: date
    end_date: date
    activate: bool = True


class SourceToggleUpdate(BaseModel):
    is_enabled: bool
    schedule_cron: Optional[str] = None


class ContactCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    organization: str = Field(default="", max_length=160)
    subject: str = Field(min_length=3, max_length=180)
    message: str = Field(min_length=10, max_length=3000)


class FlaggedReviewAction(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
    notes: str = ""


class SystemSettingsUpdate(BaseModel):
    synthetic_demo_mode: Optional[bool] = None
    collection_interval_minutes: Optional[int] = Field(default=None, ge=15, le=1440)
    respect_robots_txt: Optional[bool] = None

