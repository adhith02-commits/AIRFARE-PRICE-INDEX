from __future__ import annotations

import hashlib
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx


class SourceBlockedError(RuntimeError):
    """Raised when a remote portal enforces anti-bot, CAPTCHA, or HTTP 403/429 blocks."""


class RobotsDisallowedError(RuntimeError):
    """Raised when robots.txt forbids automated access to a target path."""


@dataclass
class CollectedQuoteDTO:
    airline_code: str
    flight_number: str
    observation_timestamp: datetime
    observation_date: date
    departure_date: date
    lead_days: int
    booking_window: str
    currency: str
    base_fare: Optional[float]
    taxes: Optional[float]
    airline_charges: float
    other_mandatory_fees: float
    total_fare: Optional[float]
    is_synthetic: bool
    raw_payload: Dict[str, Any] = field(default_factory=dict)

    def compute_dedup_hash(self, source_code: str, route_code: str) -> str:
        payload = (
            f"{source_code}|{route_code}|{self.airline_code}|"
            f"{self.observation_date.isoformat()}|{self.departure_date.isoformat()}|"
            f"{self.flight_number}|{self.booking_window}|{self.total_fare}"
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


CAPTCHA_MARKERS = (
    "captcha",
    "cf-turnstile",
    "verify you are human",
    "hcaptcha",
    "recaptcha",
    "access denied",
    "bot protection",
)


class BaseSourceAdapter(ABC):
    """Abstract base class for airline and permitted OTA fare adapters."""

    source_code: str = ""
    source_name: str = ""
    source_type: str = "airline_portal"
    base_url: str = ""
    is_synthetic_only: bool = False
    user_agent: str = "APIx-MoSPI-ResearchBot/1.0 (+https://apix.gov.in/methodology)"

    def __init__(self, timeout_seconds: int = 15, max_retries: int = 3, respect_robots: bool = True):
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.respect_robots = respect_robots
        self._robots_cache: Dict[str, RobotFileParser] = {}

    def check_robots_allowed(self, target_url: str) -> bool:
        """Verify target URL permits automated fetch under robots.txt."""
        if not self.respect_robots or not target_url:
            return True
        parsed = urlparse(target_url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = self._robots_cache.get(robots_url)
        if rp is None:
            rp = RobotFileParser()
            try:
                with httpx.Client(timeout=min(self.timeout_seconds, 5)) as client:
                    resp = client.get(robots_url, headers={"User-Agent": self.user_agent})
                if resp.status_code == 200:
                    rp.parse(resp.text.splitlines())
                else:
                    # Conservative default: allow only if explicitly reachable or fail closed on 403
                    if resp.status_code in (401, 403):
                        return False
                    rp.parse([])
            except Exception:
                return False
            self._robots_cache[robots_url] = rp
        return rp.can_fetch(self.user_agent, target_url)

    def fetch_with_backoff(self, url: str) -> httpx.Response:
        """Perform compliant HTTP GET with exponential backoff; never bypass CAPTCHA or 403/429."""
        if not self.check_robots_allowed(url):
            raise RobotsDisallowedError(f"robots.txt disallows automated access to {url}")

        last_exc: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                    resp = client.get(url, headers={"User-Agent": self.user_agent})
                if resp.status_code in (403, 429):
                    raise SourceBlockedError(
                        f"HTTP {resp.status_code} rate-limit or access restriction from {url}; halting without bypass."
                    )
                body_lower = resp.text[:4000].lower()
                if any(marker in body_lower for marker in CAPTCHA_MARKERS):
                    raise SourceBlockedError(
                        f"Anti-bot or CAPTCHA challenge detected at {url}; halting without bypass."
                    )
                resp.raise_for_status()
                return resp
            except (SourceBlockedError, RobotsDisallowedError):
                raise
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_retries - 1:
                    sleep_s = (2 ** attempt) + random.uniform(0.1, 0.4)
                    time.sleep(min(sleep_s, 4.0))
        raise RuntimeError(f"Failed after {self.max_retries} attempts: {last_exc}")

    @abstractmethod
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
        """Collect comparable economy airfare quotes for a route on observation_date."""

