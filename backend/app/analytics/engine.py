from __future__ import annotations

from datetime import date
from typing import Dict, Optional

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models.models import (
    Airline,
    CleanedQuote,
    DataSource,
    ExcludedQuote,
    NationalIndex,
    RawQuote,
    Route,
)


class AnalyticsEngine:
    """Computes comprehensive descriptive and comparative airfare analytics from cleaned observations."""

    def __init__(self, db: Session):
        self.db = db

    def compute_full_analytics(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        route_code: Optional[str] = None,
        airline_code: Optional[str] = None,
        source_code: Optional[str] = None,
    ) -> Dict:
        q = (
            self.db.query(
                CleanedQuote.observation_date,
                Route.route_code,
                Route.name.label("route_name"),
                Route.region_pair,
                Route.distance_km,
                Airline.iata_code.label("airline_code"),
                Airline.name.label("airline_name"),
                DataSource.code.label("source_code"),
                DataSource.name.label("source_name"),
                CleanedQuote.booking_window,
                CleanedQuote.lead_days,
                CleanedQuote.base_fare,
                CleanedQuote.taxes,
                CleanedQuote.airline_charges,
                CleanedQuote.other_mandatory_fees,
                CleanedQuote.total_fare,
                CleanedQuote.quality_score,
                CleanedQuote.is_synthetic,
            )
            .join(Route, CleanedQuote.route_id == Route.id)
            .join(Airline, CleanedQuote.airline_id == Airline.id)
            .join(DataSource, CleanedQuote.source_id == DataSource.id)
        )
        if start_date:
            q = q.filter(CleanedQuote.observation_date >= start_date)
        if end_date:
            q = q.filter(CleanedQuote.observation_date <= end_date)
        if route_code:
            q = q.filter(Route.route_code == route_code)
        if airline_code:
            q = q.filter(Airline.iata_code == airline_code)
        if source_code:
            q = q.filter(DataSource.code == source_code)

        rows = q.all()
        if not rows:
            return {
                "has_data": False,
                "total_cleaned_observations": 0,
                "message": "No cleaned fare observations match the selected filter criteria.",
            }

        df = pd.DataFrame(
            rows,
            columns=[
                "observation_date",
                "route_code",
                "route_name",
                "region_pair",
                "distance_km",
                "airline_code",
                "airline_name",
                "source_code",
                "source_name",
                "booking_window",
                "lead_days",
                "base_fare",
                "taxes",
                "airline_charges",
                "other_mandatory_fees",
                "total_fare",
                "quality_score",
                "is_synthetic",
            ],
        )
        obs_dt = pd.to_datetime(df["observation_date"])
        df["is_weekend"] = obs_dt.dt.day_of_week.isin([4, 5, 6])
        df["month"] = obs_dt.dt.strftime("%Y-%m")

        route_groups = []
        for r_code, grp in df.groupby("route_code"):
            fares = grp["total_fare"].to_numpy(dtype=float)
            mean_f = float(np.mean(fares))
            std_f = float(np.std(fares, ddof=0))
            q25, q50, q75 = np.percentile(fares, [25, 50, 75])
            cv = (std_f / mean_f) * 100.0 if mean_f > 0 else 0.0
            grp_sorted = grp.sort_values("observation_date")
            dates_u = sorted(grp_sorted["observation_date"].unique())
            inflation_pct = 0.0
            if len(dates_u) >= 2:
                head_dates = dates_u[: min(5, len(dates_u) // 2 or 1)]
                tail_dates = dates_u[-min(5, len(dates_u) // 2 or 1) :]
                early_avg = float(grp_sorted[grp_sorted["observation_date"].isin(head_dates)]["total_fare"].mean())
                late_avg = float(grp_sorted[grp_sorted["observation_date"].isin(tail_dates)]["total_fare"].mean())
                if early_avg > 0:
                    inflation_pct = ((late_avg - early_avg) / early_avg) * 100.0

            route_groups.append(
                {
                    "route_code": r_code,
                    "route_name": str(grp["route_name"].iloc[0]),
                    "region_pair": str(grp["region_pair"].iloc[0]),
                    "avg_total_fare": round(mean_f, 2),
                    "avg_base_fare": round(float(grp["base_fare"].mean()), 2),
                    "avg_taxes": round(float(grp["taxes"].mean()), 2),
                    "median_fare": round(float(q50), 2),
                    "iqr_dispersion": round(float(q75 - q25), 2),
                    "std_dev": round(std_f, 2),
                    "volatility_cv": round(cv, 2),
                    "min_fare": round(float(np.min(fares)), 2),
                    "max_fare": round(float(np.max(fares)), 2),
                    "period_inflation_pct": round(inflation_pct, 2),
                    "observations": int(len(grp)),
                }
            )
        route_groups.sort(key=lambda x: x["volatility_cv"], reverse=True)

        airline_groups = []
        for a_code, grp in df.groupby("airline_code"):
            avg_t = float(grp["total_fare"].mean())
            avg_b = float(grp["base_fare"].mean())
            avg_tax = float(grp["taxes"].mean())
            airline_groups.append(
                {
                    "airline_code": a_code,
                    "airline_name": str(grp["airline_name"].iloc[0]),
                    "avg_total_fare": round(avg_t, 2),
                    "avg_base_fare": round(avg_b, 2),
                    "avg_taxes": round(avg_tax, 2),
                    "tax_share_pct": round((avg_tax / avg_t) * 100.0, 2) if avg_t > 0 else 0.0,
                    "std_dev": round(float(grp["total_fare"].std(ddof=0)), 2),
                    "observations": int(len(grp)),
                }
            )
        airline_groups.sort(key=lambda x: x["avg_total_fare"])

        window_order = ["1-3", "4-7", "8-14", "15-30", "31-60"]
        booking_windows = []
        baseline_win_fare = None
        for win in window_order:
            grp = df[df["booking_window"] == win]
            if grp.empty:
                continue
            avg_t = float(grp["total_fare"].mean())
            if win == "15-30":
                baseline_win_fare = avg_t
            booking_windows.append(
                {
                    "booking_window": win,
                    "avg_lead_days": round(float(grp["lead_days"].mean()), 1),
                    "avg_total_fare": round(avg_t, 2),
                    "avg_base_fare": round(float(grp["base_fare"].mean()), 2),
                    "avg_taxes": round(float(grp["taxes"].mean()), 2),
                    "std_dev": round(float(grp["total_fare"].std(ddof=0)), 2),
                    "observations": int(len(grp)),
                }
            )
        if baseline_win_fare is None and booking_windows:
            baseline_win_fare = booking_windows[-1]["avg_total_fare"]
        for bw in booking_windows:
            bw["premium_vs_baseline_pct"] = (
                round(((bw["avg_total_fare"] - baseline_win_fare) / baseline_win_fare) * 100.0, 2)
                if baseline_win_fare
                else 0.0
            )

        wk_cmp = []
        for flag, label in [(False, "Weekday (Mon–Thu)"), (True, "Weekend (Fri–Sun)")]:
            sub = df[df["is_weekend"] == flag]
            if not sub.empty:
                wk_cmp.append(
                    {
                        "segment": label,
                        "avg_total_fare": round(float(sub["total_fare"].mean()), 2),
                        "avg_base_fare": round(float(sub["base_fare"].mean()), 2),
                        "avg_taxes": round(float(sub["taxes"].mean()), 2),
                        "observations": int(len(sub)),
                    }
                )

        regional = []
        for reg, grp in df.groupby("region_pair"):
            regional.append(
                {
                    "region_pair": reg,
                    "avg_total_fare": round(float(grp["total_fare"].mean()), 2),
                    "avg_base_fare": round(float(grp["base_fare"].mean()), 2),
                    "avg_taxes": round(float(grp["taxes"].mean()), 2),
                    "observations": int(len(grp)),
                }
            )
        regional.sort(key=lambda x: x["avg_total_fare"], reverse=True)

        daily_df = (
            df.groupby("observation_date")
            .agg(
                avg_total_fare=("total_fare", "mean"),
                avg_base_fare=("base_fare", "mean"),
                avg_taxes=("taxes", "mean"),
                observations=("total_fare", "count"),
            )
            .reset_index()
            .sort_values("observation_date")
        )
        daily_df["ma_7d"] = daily_df["avg_total_fare"].rolling(window=7, min_periods=1).mean()
        daily_df["ma_14d"] = daily_df["avg_total_fare"].rolling(window=14, min_periods=1).mean()
        daily_df["residual"] = daily_df["avg_total_fare"] - daily_df["ma_7d"]

        daily_series = [
            {
                "date": r.observation_date.isoformat(),
                "avg_total_fare": round(float(r.avg_total_fare), 2),
                "avg_base_fare": round(float(r.avg_base_fare), 2),
                "avg_taxes": round(float(r.avg_taxes), 2),
                "ma_7d": round(float(r.ma_7d), 2),
                "ma_14d": round(float(r.ma_14d), 2),
                "residual": round(float(r.residual), 2),
                "observations": int(r.observations),
            }
            for r in daily_df.itertuples(index=False)
        ]

        monthly_df = (
            df.groupby("month")
            .agg(
                avg_total_fare=("total_fare", "mean"),
                avg_base_fare=("base_fare", "mean"),
                avg_taxes=("taxes", "mean"),
                observations=("total_fare", "count"),
            )
            .reset_index()
            .sort_values("month")
        )
        monthly_series = [
            {
                "month": r.month,
                "avg_total_fare": round(float(r.avg_total_fare), 2),
                "avg_base_fare": round(float(r.avg_base_fare), 2),
                "avg_taxes": round(float(r.avg_taxes), 2),
                "observations": int(r.observations),
            }
            for r in monthly_df.itertuples(index=False)
        ]

        heatmap = []
        for r_code, grp in df.groupby("route_code"):
            row_map = {"route_code": r_code, "route_name": str(grp["route_name"].iloc[0])}
            for win in window_order:
                w_sub = grp[grp["booking_window"] == win]
                row_map[win] = round(float(w_sub["total_fare"].mean()), 2) if not w_sub.empty else None
            heatmap.append(row_map)

        lead_fare_corr = (
            round(float(df["lead_days"].corr(df["total_fare"])), 4)
            if df["lead_days"].nunique() > 1 and df["total_fare"].nunique() > 1
            else 0.0
        )
        dist_fare_corr = (
            round(float(df["distance_km"].corr(df["total_fare"])), 4)
            if df["distance_km"].nunique() > 1 and df["total_fare"].nunique() > 1
            else 0.0
        )

        avg_total_all = float(df["total_fare"].mean())
        avg_base_all = float(df["base_fare"].mean())
        avg_taxes_all = float(df["taxes"].mean())
        avg_charges_all = float((df["airline_charges"] + df["other_mandatory_fees"]).mean())

        source_coverage = [
            {
                "source_code": s_code,
                "source_name": str(grp["source_name"].iloc[0]),
                "observations": int(len(grp)),
                "share_pct": round((len(grp) / len(df)) * 100.0, 2),
                "avg_quality_score": round(float(grp["quality_score"].mean()), 2),
            }
            for s_code, grp in df.groupby("source_code")
        ]

        return {
            "has_data": True,
            "is_synthetic_included": bool(df["is_synthetic"].any()),
            "total_cleaned_observations": int(len(df)),
            "date_range": {
                "start": df["observation_date"].min().isoformat(),
                "end": df["observation_date"].max().isoformat(),
                "distinct_days": int(df["observation_date"].nunique()),
            },
            "fare_decomposition": {
                "avg_total_fare": round(avg_total_all, 2),
                "avg_base_fare": round(avg_base_all, 2),
                "avg_taxes": round(avg_taxes_all, 2),
                "avg_mandatory_charges": round(avg_charges_all, 2),
                "tax_share_pct": round((avg_taxes_all / avg_total_all) * 100.0, 2) if avg_total_all else 0.0,
            },
            "correlations": {
                "lead_days_vs_total_fare": lead_fare_corr,
                "distance_km_vs_total_fare": dist_fare_corr,
                "statistical_note": "Pearson correlation coefficients measure linear association in observed fares and do not imply causal pricing behavior.",
            },
            "trend_decomposition_available": len(daily_series) >= 14,
            "route_comparison": route_groups,
            "airline_comparison": airline_groups,
            "booking_window_curve": booking_windows,
            "weekend_vs_weekday": wk_cmp,
            "regional_comparison": regional,
            "daily_moving_averages": daily_series,
            "monthly_trends": monthly_series,
            "heatmap": heatmap,
            "source_coverage": source_coverage,
        }

    def get_data_quality_summary(self) -> Dict:
        total_raw = self.db.query(RawQuote).count()
        total_cleaned = self.db.query(CleanedQuote).count()
        total_excluded = self.db.query(ExcludedQuote).count()
        excluded_rows = self.db.query(ExcludedQuote.exclusion_reason, ExcludedQuote.review_status).all()

        by_reason: Dict[str, int] = {}
        by_review: Dict[str, int] = {}
        for reason, rev in excluded_rows:
            by_reason[reason] = by_reason.get(reason, 0) + 1
            by_review[rev] = by_review.get(rev, 0) + 1

        daily_quality = self.db.query(NationalIndex).order_by(NationalIndex.index_date.asc()).all()
        return {
            "total_raw_quotes": total_raw,
            "total_cleaned_quotes": total_cleaned,
            "total_excluded_quotes": total_excluded,
            "retention_rate_pct": round((total_cleaned / total_raw) * 100.0, 2) if total_raw else 100.0,
            "exclusion_breakdown": [{"reason": k, "count": v} for k, v in by_reason.items()],
            "review_status_breakdown": [{"status": k, "count": v} for k, v in by_review.items()],
            "daily_quality_series": [
                {
                    "date": n.index_date.isoformat(),
                    "quality_score": n.data_quality_score,
                    "observations": n.total_observations,
                    "routes_covered": n.routes_covered,
                }
                for n in daily_quality
            ],
        }
