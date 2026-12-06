from __future__ import annotations

import hashlib
import math
import random
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Type

from app.scrapers.base import BaseSourceAdapter, CollectedQuoteDTO, SourceBlockedError


WINDOW_MIDPOINT_DAYS: Dict[str, int] = {
    "1-3": 2,
    "4-7": 5,
    "8-14": 11,
    "15-30": 21,
    "31-60": 42,
}

# Yield multipliers relative to 15-30 day baseline window
WINDOW_MULTIPLIER: Dict[str, float] = {
    "1-3": 1.46,
    "4-7": 1.24,
    "8-14": 1.09,
    "15-30": 1.00,
    "31-60": 0.91,
}

# Airline base price positioning factors
AIRLINE_FACTOR: Dict[str, float] = {
    "6E": 0.98,   # IndiGo
    "AI": 1.14,   # Air India
    "IX": 0.95,   # Air India Express
    "QP": 0.93,   # Akasa Air
    "SG": 1.01,   # SpiceJet
}

# Source fee dispersion (OTA convenience vs direct portal)
SOURCE_FEE_PROFILE: Dict[str, float] = {
    "SYNTHETIC_DEMO_FEED": 0.0,
    "INDIGO_PORTAL": 0.0,
    "AIRINDIA_PORTAL": 0.0,
    "AIX_PORTAL": 0.0,
    "AKASA_PORTAL": 0.0,
    "SPICEJET_PORTAL": 0.0,
    "OFFICIAL_AIRLINE_FEED": 150.0,
    "PERMITTED_OTA_AGGREGATOR": 325.0,
}


def deterministic_rng(seed_str: str) -> random.Random:
    seed_int = int(hashlib.sha256(seed_str.encode("utf-8")).hexdigest()[:16], 16)
    return random.Random(seed_int)


class SyntheticDemoAdapter(BaseSourceAdapter):
    """
    Reproducible synthetic airfare observation generator for development & SIH demonstration.
    Every quote produced is explicitly tagged `is_synthetic=True` and never masquerades as live data.
    """

    source_code = "SYNTHETIC_DEMO_FEED"
    source_name = "APIx Reproducible Synthetic Feed"
    source_type = "synthetic_demo"
    base_url = "internal://synthetic-generator"
    is_synthetic_only = True

    def collect_route_quotes(
        self,
        route_code: str,
        origin_iata: str,
        dest_iata: str,
        distance_km: int,
        observation_date: date,
        booking_windows: List[str],
        airlines: List[str],
    ) -> List[CollectedQuoteDTO]:
        quotes: List[CollectedQuoteDTO] = []
        obs_ts = datetime.combine(observation_date, datetime.min.time(), tzinfo=timezone.utc) + timedelta(
            hours=9, minutes=30
        )

        # Macro time-series drift: slight seasonal inflation + weekly weekend peak
        day_index = (observation_date - date(2026, 1, 1)).days
        macro_trend = 1.0 + 0.0011 * max(day_index, 0) + 0.035 * math.sin(day_index / 9.5)
        is_weekend_obs = observation_date.weekday() in (4, 5, 6)
        weekend_boost = 1.06 if is_weekend_obs else 1.0

        # Distance-calibrated baseline fare (INR)
        distance_base = 2450.0 + distance_km * 2.15

        for window in booking_windows:
            lead_days = WINDOW_MIDPOINT_DAYS.get(window, 14)
            dep_date = observation_date + timedelta(days=lead_days)
            dep_weekend = 1.08 if dep_date.weekday() in (4, 5, 6) else 1.0
            win_mult = WINDOW_MULTIPLIER.get(window, 1.0)

            for airline_code in airlines:
                rng = deterministic_rng(f"{route_code}|{observation_date.isoformat()}|{window}|{airline_code}")
                carrier_mult = AIRLINE_FACTOR.get(airline_code, 1.0)
                noise = rng.uniform(0.94, 1.07)

                base_fare = round(
                    distance_base * win_mult * carrier_mult * macro_trend * weekend_boost * dep_weekend * noise,
                    2,
                )
                # India domestic aviation taxes: 5% GST on economy base + UDF/ASF/PSF (~₹420-₹680)
                udf_psf = round(rng.uniform(410.0, 660.0), 2)
                gst = round(base_fare * 0.05, 2)
                taxes = round(gst + udf_psf, 2)
                airline_charges = round(rng.uniform(120.0, 260.0), 2)
                other_mandatory = round(SOURCE_FEE_PROFILE.get(self.source_code, 0.0), 2)
                total_fare = round(base_fare + taxes + airline_charges + other_mandatory, 2)

                flight_num = f"{airline_code}-{rng.randint(101, 989)}"

                # Inject ~2% realistic anomalies so the cleaning & audit pipeline demonstrates real detection
                anomaly_roll = rng.random()
                if anomaly_roll < 0.012:
                    # Extreme outlier spike (e.g., charter/erroneous tariff)
                    total_fare = round(total_fare * 4.4, 2)
                    base_fare = round(base_fare * 4.6, 2)
                elif anomaly_roll < 0.018:
                    # Negative / zero invalid fare test case
                    total_fare = -150.0

                dto = CollectedQuoteDTO(
                    airline_code=airline_code,
                    flight_number=flight_num,
                    observation_timestamp=obs_ts,
                    observation_date=observation_date,
                    departure_date=dep_date,
                    lead_days=lead_days,
                    booking_window=window,
                    currency="INR",
                    base_fare=base_fare,
                    taxes=taxes,
                    airline_charges=airline_charges,
                    other_mandatory_fees=other_mandatory,
                    total_fare=total_fare,
                    is_synthetic=True,
                    raw_payload={
                        "origin": origin_iata,
                        "destination": dest_iata,
                        "generator": "apix_reproducible_v1",
                        "gst_component": gst,
                        "udf_psf_component": udf_psf,
                        "synthetic_notice": "Demonstration synthetic price observation",
                    },
                )
                quotes.append(dto)

                # Inject occasional duplicate (~1%) for dedup verification
                if anomaly_roll > 0.99:
                    quotes.append(dto)

        return quotes


class LivePortalAdapterTemplate(BaseSourceAdapter):
    """
    Base template for real airline & permitted OTA portal adapters.
    Respects robots.txt, rate limits, and halts cleanly if external permissions/APIs are unavailable.
    Never fabricates live data when external endpoints block or require credentials.
    """

    required_env_hint: str = "Permitted partner endpoint or API credentials"

    def collect_route_quotes(
        self,
        route_code: str,
        origin_iata: str,
        dest_iata: str,
        distance_km: int,
        observation_date: date,
        booking_windows: List[str],
        airlines: List[str],
    ) -> List[CollectedQuoteDTO]:
        if not self.base_url or self.base_url.startswith("pending://"):
            raise SourceBlockedError(
                f"{self.source_name} live integration is pending permitted API credentials or explicit portal authorization ({self.required_env_hint})."
            )
        # Compliant probe via robots.txt + exponential backoff fetch
        self.fetch_with_backoff(self.base_url)
        return []


class IndiGoAdapter(LivePortalAdapterTemplate):
    source_code = "INDIGO_PORTAL"
    source_name = "IndiGo (6E) Direct Portal Adapter"
    source_type = "airline_portal"
    base_url = "pending://api.goindigo.in/v1/fares"
    required_env_hint = "IndiGo NDC / Authorized Fare Partner API"


class AirIndiaAdapter(LivePortalAdapterTemplate):
    source_code = "AIRINDIA_PORTAL"
    source_name = "Air India (AI) Official Portal Adapter"
    source_type = "airline_portal"
    base_url = "pending://api.airindia.com/v1/fares"
    required_env_hint = "Air India Direct / GDS Authorized Feed"


class AirIndiaExpressAdapter(LivePortalAdapterTemplate):
    source_code = "AIX_PORTAL"
    source_name = "Air India Express (IX) Portal Adapter"
    source_type = "airline_portal"
    base_url = "pending://api.airindiaexpress.com/v1/fares"
    required_env_hint = "Air India Express Partner Feed"


class AkasaAirAdapter(LivePortalAdapterTemplate):
    source_code = "AKASA_PORTAL"
    source_name = "Akasa Air (QP) Portal Adapter"
    source_type = "airline_portal"
    base_url = "pending://api.akasaair.com/v1/fares"
    required_env_hint = "Akasa Air Partner Fare Endpoint"


class SpiceJetAdapter(LivePortalAdapterTemplate):
    source_code = "SPICEJET_PORTAL"
    source_name = "SpiceJet (SG) Portal Adapter"
    source_type = "airline_portal"
    base_url = "pending://api.spicejet.com/v1/fares"
    required_env_hint = "SpiceJet Partner Fare Feed"


class OfficialAirlinePortalAdapter(LivePortalAdapterTemplate):
    source_code = "OFFICIAL_AIRLINE_FEED"
    source_name = "DGCA / Official Airline Tariff Feed"
    source_type = "official_api"
    base_url = "pending://aviation-tariff-gateway.gov.in/v1/fares"
    required_env_hint = "MoSPI / MoCA Official Tariff Exchange"


class PermittedOtaAdapter(LivePortalAdapterTemplate):
    source_code = "PERMITTED_OTA_AGGREGATOR"
    source_name = "Permitted OTA Meta-Search Adapter"
    source_type = "ota"
    base_url = "pending://ota-partner-api.example.in/v1/search"
    required_env_hint = "Authorized OTA Affiliate / Public Price Feed"


ADAPTER_REGISTRY: Dict[str, Type[BaseSourceAdapter]] = {
    "SYNTHETIC_DEMO_FEED": SyntheticDemoAdapter,
    "INDIGO_PORTAL": IndiGoAdapter,
    "AIRINDIA_PORTAL": AirIndiaAdapter,
    "AIX_PORTAL": AirIndiaExpressAdapter,
    "AKASA_PORTAL": AkasaAirAdapter,
    "SPICEJET_PORTAL": SpiceJetAdapter,
    "OFFICIAL_AIRLINE_FEED": OfficialAirlinePortalAdapter,
    "PERMITTED_OTA_AGGREGATOR": PermittedOtaAdapter,
}

