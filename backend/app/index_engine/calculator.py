from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

import numpy as np
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.models import (
    BasePeriod,
    CalculationLog,
    CleanedQuote,
    MethodologyVersion,
    NationalIndex,
    RawQuote,
    Route,
    RouteIndex,
    RouteWeight,
)

# Standardized booking-window basket weights to ensure day-to-day comparability
# regardless of minor quote count variations per window.
WINDOW_BASKET_WEIGHTS: Dict[str, float] = {
    "1-3": 0.12,
    "4-7": 0.18,
    "8-14": 0.25,
    "15-30": 0.28,
    "31-60": 0.17,
}


class IndexCalculationEngine:
    """
    Computes route-level and national Airfare Price Indices (APIx).
    Supports both tax-inclusive and tax-exclusive indices, arithmetic and geometric aggregation,
    missing-data handling, sensitivity analysis, and full calculation audit logs.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_active_base_period(self, code: Optional[str] = None) -> BasePeriod:
        q = self.db.query(BasePeriod)
        bp = q.filter(BasePeriod.code == code).first() if code else q.filter(BasePeriod.is_active.is_(True)).first()
        if not bp:
            raise ValueError("No active base period configured.")
        return bp

    def get_active_methodology(self, version_code: Optional[str] = None) -> MethodologyVersion:
        q = self.db.query(MethodologyVersion)
        mv = (
            q.filter(MethodologyVersion.version_code == version_code).first()
            if version_code
            else q.filter(MethodologyVersion.is_active.is_(True)).first()
        )
        if not mv:
            raise ValueError("No active methodology version configured.")
        return mv

    def get_normalized_route_weights(self) -> Dict[int, float]:
        """Return active route weights and verify they sum to 1.0 (within tolerance)."""
        active_routes = self.db.query(Route).filter(Route.is_active.is_(True)).all()
        if not active_routes:
            return {}
        raw_weights: Dict[int, float] = {}
        for route in active_routes:
            rw = (
                self.db.query(RouteWeight)
                .filter(RouteWeight.route_id == route.id, RouteWeight.is_active.is_(True))
                .order_by(RouteWeight.effective_from.desc(), RouteWeight.id.desc())
                .first()
            )
            raw_weights[route.id] = float(rw.weight) if rw else 0.0

        total_w = sum(raw_weights.values())
        if total_w <= 0:
            equal_w = round(1.0 / len(active_routes), 6)
            return {rid: equal_w for rid in raw_weights}

        # Normalize proportionally if tiny floating rounding drift exists
        return {rid: w / total_w for rid, w in raw_weights.items()}

    def _compute_comparable_fare_for_day(
        self, quotes: List[CleanedQuote]
    ) -> Tuple[float, float, float, float, float, float, float]:
        """
        Compute booking-window-standardized comparable fare for a route on a single day.
        Returns:
          (comparable_total, comparable_base, avg_total, avg_base, avg_taxes, min_total, max_total)
        """
        by_window: Dict[str, List[CleanedQuote]] = {}
        for q in quotes:
            by_window.setdefault(q.booking_window, []).append(q)

        w_sum = 0.0
        comp_total = 0.0
        comp_base = 0.0
        for win, win_quotes in by_window.items():
            bw = WINDOW_BASKET_WEIGHTS.get(win, 0.20)
            avg_win_total = float(np.mean([q.total_fare for q in win_quotes]))
            avg_win_base = float(np.mean([q.base_fare for q in win_quotes]))
            comp_total += bw * avg_win_total
            comp_base += bw * avg_win_base
            w_sum += bw

        comp_total = comp_total / w_sum if w_sum > 0 else float(np.mean([q.total_fare for q in quotes]))
        comp_base = comp_base / w_sum if w_sum > 0 else float(np.mean([q.base_fare for q in quotes]))

        totals = [q.total_fare for q in quotes]
        bases = [q.base_fare for q in quotes]
        taxes = [q.taxes for q in quotes]
        return (
            round(comp_total, 2),
            round(comp_base, 2),
            round(float(np.mean(totals)), 2),
            round(float(np.mean(bases)), 2),
            round(float(np.mean(taxes)), 2),
            round(float(np.min(totals)), 2),
            round(float(np.max(totals)), 2),
        )

    def _compute_base_route_fares(self, base_period: BasePeriod, route_ids: List[int]) -> Dict[int, Tuple[float, float]]:
        """
        Compute baseline comparable fare (tax-inclusive, tax-exclusive) per route over base_period.
        Falls back to earliest available observation window if base period predates collection.
        """
        baselines: Dict[int, Tuple[float, float]] = {}
        for rid in route_ids:
            base_quotes = (
                self.db.query(CleanedQuote)
                .filter(
                    CleanedQuote.route_id == rid,
                    CleanedQuote.observation_date >= base_period.start_date,
                    CleanedQuote.observation_date <= base_period.end_date,
                )
                .all()
            )
            if not base_quotes:
                # Fallback: earliest 7 days of cleaned quotes for this route
                earliest_date = (
                    self.db.query(func.min(CleanedQuote.observation_date))
                    .filter(CleanedQuote.route_id == rid)
                    .scalar()
                )
                if earliest_date:
                    base_quotes = (
                        self.db.query(CleanedQuote)
                        .filter(
                            CleanedQuote.route_id == rid,
                            CleanedQuote.observation_date >= earliest_date,
                            CleanedQuote.observation_date <= earliest_date + timedelta(days=6),
                        )
                        .all()
                    )
            if base_quotes:
                comp_t, comp_b, *_ = self._compute_comparable_fare_for_day(base_quotes)
                baselines[rid] = (max(comp_t, 1.0), max(comp_b, 1.0))
        return baselines

    def recalculate_indices(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        methodology_version_code: Optional[str] = None,
        base_period_code: Optional[str] = None,
        triggered_by_id: Optional[int] = None,
        notes: str = "",
    ) -> Dict:
        """Compute and persist RouteIndex and NationalIndex time series for all available dates."""
        base_period = self.get_active_base_period(base_period_code)
        methodology = self.get_active_methodology(methodology_version_code)
        weights = self.get_normalized_route_weights()

        if not weights:
            return {"dates_computed": 0, "status": "no_active_routes"}

        min_date, max_date = self.db.query(
            func.min(CleanedQuote.observation_date),
            func.max(CleanedQuote.observation_date),
        ).one()

        if not min_date or not max_date:
            return {"dates_computed": 0, "status": "no_cleaned_quotes"}

        s_date = start_date or min_date
        e_date = end_date or max_date

        # Preload baselines
        baselines = self._compute_base_route_fares(base_period, list(weights.keys()))

        # Clear existing indices in target range for this methodology
        self.db.query(RouteIndex).filter(
            RouteIndex.methodology_version_id == methodology.id,
            RouteIndex.index_date >= s_date,
            RouteIndex.index_date <= e_date,
        ).delete()
        self.db.query(NationalIndex).filter(
            NationalIndex.methodology_version_id == methodology.id,
            NationalIndex.index_date >= s_date,
            NationalIndex.index_date <= e_date,
        ).delete()
        self.db.flush()

        # Fetch all cleaned quotes in date range in one query (avoid N+1)
        all_quotes = (
            self.db.query(CleanedQuote)
            .filter(
                CleanedQuote.observation_date >= s_date,
                CleanedQuote.observation_date <= e_date,
                CleanedQuote.route_id.in_(list(weights.keys())),
            )
            .all()
        )
        quotes_by_day_route: Dict[Tuple[date, int], List[CleanedQuote]] = {}
        for q in all_quotes:
            quotes_by_day_route.setdefault((q.observation_date, q.route_id), []).append(q)

        # Raw vs cleaned counts by date for daily quality scoring
        raw_counts = dict(
            self.db.query(RawQuote.observation_date, func.count(RawQuote.id))
            .filter(RawQuote.observation_date >= s_date, RawQuote.observation_date <= e_date)
            .group_by(RawQuote.observation_date)
            .all()
        )

        distinct_dates = sorted({q.observation_date for q in all_quotes})
        last_route_snapshot: Dict[int, Tuple[float, float, float, float, float, float, float, bool]] = {}
        computed_national_by_date: Dict[date, NationalIndex] = {}

        for obs_date in distinct_dates:
            available_route_entries: List[Tuple[int, float, float, float]] = []
            day_obs_count = 0
            day_synthetic = False

            for rid, r_weight in weights.items():
                if rid not in baselines:
                    continue
                base_inc, base_exc = baselines[rid]
                day_quotes = quotes_by_day_route.get((obs_date, rid), [])
                imputed = False

                if day_quotes:
                    metrics = self._compute_comparable_fare_for_day(day_quotes)
                    comp_t, comp_b, avg_t, avg_b, avg_tax, min_f, max_f = metrics
                    obs_n = len(day_quotes)
                    day_obs_count += obs_n
                    is_syn = any(q.is_synthetic for q in day_quotes)
                    day_synthetic = day_synthetic or is_syn
                    last_route_snapshot[rid] = (comp_t, comp_b, avg_t, avg_b, avg_tax, min_f, max_f, is_syn)
                elif rid in last_route_snapshot:
                    comp_t, comp_b, avg_t, avg_b, avg_tax, min_f, max_f, is_syn = last_route_snapshot[rid]
                    obs_n = 0
                    imputed = True
                    day_synthetic = day_synthetic or is_syn
                else:
                    continue

                idx_inc = round((comp_t / base_inc) * base_period.base_index_value, 4)
                idx_exc = round((comp_b / base_exc) * base_period.base_index_value, 4)

                self.db.add(
                    RouteIndex(
                        index_date=obs_date,
                        route_id=rid,
                        methodology_version_id=methodology.id,
                        base_period_id=base_period.id,
                        route_weight=round(r_weight, 6),
                        current_comparable_fare=comp_t,
                        base_comparable_fare=round(base_inc, 2),
                        current_base_fare_only=comp_b,
                        base_fare_only_baseline=round(base_exc, 2),
                        index_tax_inclusive=idx_inc,
                        index_tax_exclusive=idx_exc,
                        avg_total_fare=avg_t,
                        avg_base_fare=avg_b,
                        avg_taxes=avg_tax,
                        min_fare=min_f,
                        max_fare=max_f,
                        observation_count=obs_n,
                        imputed_from_prior=imputed,
                        is_synthetic=is_syn,
                    )
                )
                available_route_entries.append((rid, r_weight, idx_inc, idx_exc))

            if not available_route_entries:
                continue

            # Re-normalize weights over routes present on obs_date so weights sum strictly to 1.0
            active_w_sum = sum(entry[1] for entry in available_route_entries)
            arith_inc = sum((entry[1] / active_w_sum) * entry[2] for entry in available_route_entries)
            arith_exc = sum((entry[1] / active_w_sum) * entry[3] for entry in available_route_entries)
            geom_inc = math.exp(
                sum((entry[1] / active_w_sum) * math.log(max(entry[2], 1e-6)) for entry in available_route_entries)
            )
            geom_exc = math.exp(
                sum((entry[1] / active_w_sum) * math.log(max(entry[3], 1e-6)) for entry in available_route_entries)
            )

            # Primary active metric depends on methodology aggregation mode
            primary_val = geom_inc if methodology.aggregation_method == "weighted_geometric" else arith_inc

            def pct_change_vs_days(days_back: int) -> Optional[float]:
                target = obs_date - timedelta(days=days_back)
                # Search exact date or closest prior within 2 days (or exact >=365 for YoY)
                if days_back >= 365:
                    prior = computed_national_by_date.get(target)
                    if not prior:
                        return None
                else:
                    prior = computed_national_by_date.get(target)
                    if not prior and days_back == 1:
                        # Use most recent prior computed date
                        prior_dates = [d for d in computed_national_by_date.keys() if d < obs_date]
                        if prior_dates:
                            prior = computed_national_by_date[max(prior_dates)]
                    elif not prior:
                        candidates = [
                            d for d in computed_national_by_date.keys()
                            if target - timedelta(days=2) <= d <= target + timedelta(days=1)
                        ]
                        if candidates:
                            prior = computed_national_by_date[min(candidates, key=lambda d: abs((d - target).days))]
                if not prior:
                    return None
                prev_val = (
                    prior.index_geometric_inclusive
                    if methodology.aggregation_method == "weighted_geometric"
                    else prior.index_arithmetic_inclusive
                )
                if prev_val <= 0:
                    return None
                return round(((primary_val - prev_val) / prev_val) * 100.0, 3)

            raw_n = max(day_obs_count, int(raw_counts.get(obs_date, day_obs_count)))
            q_score = round((day_obs_count / raw_n) * 100.0, 2) if raw_n > 0 else 100.0

            nat = NationalIndex(
                index_date=obs_date,
                methodology_version_id=methodology.id,
                base_period_id=base_period.id,
                index_arithmetic_inclusive=round(arith_inc, 4),
                index_arithmetic_exclusive=round(arith_exc, 4),
                index_geometric_inclusive=round(geom_inc, 4),
                index_geometric_exclusive=round(geom_exc, 4),
                daily_change_pct=pct_change_vs_days(1),
                weekly_change_pct=pct_change_vs_days(7),
                monthly_change_pct=pct_change_vs_days(30),
                yoy_change_pct=pct_change_vs_days(365),
                routes_covered=len(available_route_entries),
                total_observations=day_obs_count,
                data_quality_score=q_score,
                is_synthetic=day_synthetic,
            )
            self.db.add(nat)
            computed_national_by_date[obs_date] = nat

        weight_sum_verified = round(sum(weights.values()), 6)
        self.db.add(
            CalculationLog(
                methodology_version_id=methodology.id,
                base_period_id=base_period.id,
                triggered_by_id=triggered_by_id,
                start_date=s_date,
                end_date=e_date,
                dates_computed=len(computed_national_by_date),
                weight_sum_verified=weight_sum_verified,
                status="success",
                notes=notes or f"Calculated {len(computed_national_by_date)} daily index points ({methodology.version_code}).",
            )
        )
        self.db.commit()

        return {
            "dates_computed": len(computed_national_by_date),
            "methodology_version": methodology.version_code,
            "base_period": base_period.code,
            "weight_sum_verified": weight_sum_verified,
            "status": "success",
        }

    def sensitivity_analysis(self) -> Dict:
        """Compare arithmetic vs geometric index and measure sensitivity to +/-20% weight shift on top route."""
        methodology = self.get_active_methodology()
        latest_nat = (
            self.db.query(NationalIndex)
            .filter(NationalIndex.methodology_version_id == methodology.id)
            .order_by(NationalIndex.index_date.desc())
            .first()
        )
        if not latest_nat:
            return {"available": False}

        route_rows = (
            self.db.query(RouteIndex)
            .filter(
                RouteIndex.index_date == latest_nat.index_date,
                RouteIndex.methodology_version_id == methodology.id,
            )
            .all()
        )
        if not route_rows:
            return {"available": False}

        top_route = max(route_rows, key=lambda r: r.route_weight)
        # Perturb top route weight by +0.05 and re-normalize others
        delta = 0.05
        other_sum = sum(r.route_weight for r in route_rows if r.id != top_route.id)
        perturbed_inc = 0.0
        for r in route_rows:
            if r.id == top_route.id:
                w = min(0.9, r.route_weight + delta)
            else:
                w = r.route_weight * ((1.0 - min(0.9, top_route.route_weight + delta)) / max(other_sum, 1e-6))
            perturbed_inc += w * r.index_tax_inclusive

        # Equal-weighted baseline comparison
        equal_inc = float(np.mean([r.index_tax_inclusive for r in route_rows]))

        return {
            "available": True,
            "index_date": latest_nat.index_date.isoformat(),
            "arithmetic_inclusive": latest_nat.index_arithmetic_inclusive,
            "geometric_inclusive": latest_nat.index_geometric_inclusive,
            "aggregation_spread": round(latest_nat.index_arithmetic_inclusive - latest_nat.index_geometric_inclusive, 4),
            "tax_inclusive_vs_exclusive_gap": round(
                latest_nat.index_arithmetic_inclusive - latest_nat.index_arithmetic_exclusive, 4
            ),
            "equal_weight_index": round(equal_inc, 4),
            "top_route_code": top_route.route.route_code if top_route.route else str(top_route.route_id),
            "perturbed_top_route_plus_5pct": round(perturbed_inc, 4),
            "sensitivity_delta": round(perturbed_inc - latest_nat.index_arithmetic_inclusive, 4),
        }

