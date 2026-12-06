from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models.models import CleanedQuote, ExcludedQuote, RawQuote


class DataCleaningService:
    """
    Pandas & NumPy-backed validation, deduplication, fare decomposition, and outlier detection pipeline.
    Never silently drops records: every rejected record is preserved in `excluded_quotes` with reason & z-score.
    """

    MIN_VALID_FARE_INR = 800.0
    MAX_VALID_FARE_INR = 75000.0

    def __init__(self, db: Session):
        self.db = db

    def process_pending_quotes(self, reprocess_all: bool = False) -> Dict:
        if reprocess_all:
            self.db.query(CleanedQuote).delete()
            self.db.query(ExcludedQuote).delete()
            self.db.query(RawQuote).update({"processing_status": "pending"})
            self.db.flush()

        pending = (
            self.db.query(
                RawQuote.id,
                RawQuote.source_id,
                RawQuote.route_id,
                RawQuote.airline_id,
                RawQuote.observation_timestamp,
                RawQuote.observation_date,
                RawQuote.departure_date,
                RawQuote.lead_days,
                RawQuote.booking_window,
                RawQuote.flight_number,
                RawQuote.currency,
                RawQuote.base_fare,
                RawQuote.taxes,
                RawQuote.airline_charges,
                RawQuote.other_mandatory_fees,
                RawQuote.total_fare,
                RawQuote.dedup_hash,
                RawQuote.is_synthetic,
            )
            .filter(RawQuote.processing_status == "pending")
            .order_by(RawQuote.id.asc())
            .all()
        )
        if not pending:
            return {"processed": 0, "cleaned": 0, "excluded": 0, "quality_score": 100.0}

        df = pd.DataFrame(
            pending,
            columns=[
                "id",
                "source_id",
                "route_id",
                "airline_id",
                "observation_timestamp",
                "observation_date",
                "departure_date",
                "lead_days",
                "booking_window",
                "flight_number",
                "currency",
                "base_fare",
                "taxes",
                "airline_charges",
                "other_mandatory_fees",
                "total_fare",
                "dedup_hash",
                "is_synthetic",
            ],
        )

        existing_hashes = {
            row[0]
            for row in self.db.query(RawQuote.dedup_hash)
            .filter(RawQuote.processing_status == "cleaned")
            .all()
        }

        excluded_rows: List[ExcludedQuote] = []
        excluded_ids: List[int] = []
        cleaned_ids: List[int] = []
        valid_mask = np.ones(len(df), dtype=bool)

        def flag_rows(mask_arr: np.ndarray, reason: str, detail_fn):
            nonlocal valid_mask
            indices = np.where(valid_mask & mask_arr)[0]
            for pos in indices:
                row = df.iloc[pos]
                rid = int(row["id"])
                excluded_ids.append(rid)
                excluded_rows.append(
                    ExcludedQuote(
                        raw_quote_id=rid,
                        source_id=int(row["source_id"]),
                        route_id=int(row["route_id"]),
                        observation_date=row["observation_date"],
                        exclusion_reason=reason,
                        details=detail_fn(row),
                        z_score=None,
                        review_status="flagged",
                    )
                )
            valid_mask = valid_mask & (~mask_arr)

        # 1. Currency check
        flag_rows(
            (df["currency"].fillna("") != "INR").to_numpy(),
            "currency_mismatch",
            lambda r: f"Unsupported currency '{r['currency']}'; expected INR.",
        )

        # 2. Missing required fields
        missing_mask = (
            df["base_fare"].isna()
            | df["taxes"].isna()
            | df["total_fare"].isna()
            | df["booking_window"].isna()
        ).to_numpy()
        flag_rows(
            missing_mask,
            "missing_field",
            lambda r: "Missing base_fare, taxes, total_fare, or booking_window.",
        )

        # 3. Invalid fare bounds & component consistency
        numeric_total = pd.to_numeric(df["total_fare"], errors="coerce").fillna(-1.0)
        numeric_base = pd.to_numeric(df["base_fare"], errors="coerce").fillna(-1.0)
        numeric_taxes = pd.to_numeric(df["taxes"], errors="coerce").fillna(-1.0)
        recomputed_total = (
            numeric_base
            + numeric_taxes
            + pd.to_numeric(df["airline_charges"], errors="coerce").fillna(0.0)
            + pd.to_numeric(df["other_mandatory_fees"], errors="coerce").fillna(0.0)
        )
        invalid_fare_mask = (
            (numeric_total < self.MIN_VALID_FARE_INR)
            | (numeric_total > self.MAX_VALID_FARE_INR)
            | (numeric_base <= 0.0)
            | (numeric_taxes < 0.0)
            | ((recomputed_total - numeric_total).abs() > 25.0)
        ).to_numpy()
        flag_rows(
            invalid_fare_mask,
            "invalid_fare",
            lambda r: (
                f"Invalid fare bounds or decomposition mismatch: total={r['total_fare']}, "
                f"base={r['base_fare']}, taxes={r['taxes']}."
            ),
        )

        # 4. Duplicate removal
        seen_batch = set(existing_hashes)
        dup_flags = np.zeros(len(df), dtype=bool)
        hashes = df["dedup_hash"].tolist()
        for pos in range(len(df)):
            if not valid_mask[pos]:
                continue
            h = hashes[pos]
            if h in seen_batch:
                dup_flags[pos] = True
            else:
                seen_batch.add(h)
        flag_rows(
            dup_flags,
            "duplicate",
            lambda r: f"Duplicate observation hash {str(r['dedup_hash'])[:12]} for flight {r['flight_number']}.",
        )

        # 5. Statistical Outlier Detection (IQR & Z-score > 3.0 per route + booking_window)
        survivors = df.loc[valid_mask].copy()
        cleaned_rows: List[CleanedQuote] = []
        outlier_count = 0
        now_utc = datetime.now(timezone.utc)

        if not survivors.empty:
            survivors["total_fare_f"] = survivors["total_fare"].astype(float)
            group_stats = survivors.groupby(["route_id", "booking_window"])["total_fare_f"]
            q1 = group_stats.transform(lambda s: np.percentile(s, 25))
            q3 = group_stats.transform(lambda s: np.percentile(s, 75))
            iqr = np.maximum(q3 - q1, 1.0)
            upper_iqr = q3 + 2.2 * iqr
            lower_iqr = np.maximum(self.MIN_VALID_FARE_INR, q1 - 1.8 * iqr)

            grp_mean = group_stats.transform("mean")
            grp_std = group_stats.transform(lambda s: float(np.std(s, ddof=0)))
            z_scores = np.where(grp_std > 1e-6, (survivors["total_fare_f"] - grp_mean) / grp_std, 0.0)
            survivors["z_score"] = z_scores
            survivors["is_outlier"] = (
                (survivors["total_fare_f"] > upper_iqr)
                | (survivors["total_fare_f"] < lower_iqr)
                | (np.abs(z_scores) > 3.0)
            )

            for row in survivors.itertuples(index=False):
                rid = int(row.id)
                if bool(row.is_outlier):
                    excluded_ids.append(rid)
                    z_val = round(float(row.z_score), 3)
                    excluded_rows.append(
                        ExcludedQuote(
                            raw_quote_id=rid,
                            source_id=int(row.source_id),
                            route_id=int(row.route_id),
                            observation_date=row.observation_date,
                            exclusion_reason="outlier_iqr" if abs(z_val) <= 3.0 else "outlier_zscore",
                            details=(
                                f"Statistical fare anomaly INR {row.total_fare_f:.2f} "
                                f"(z={z_val:.2f}) in window {row.booking_window}."
                            ),
                            z_score=z_val,
                            review_status="flagged",
                        )
                    )
                    outlier_count += 1
                else:
                    cleaned_ids.append(rid)
                    q_score = round(max(70.0, 100.0 - min(25.0, abs(float(row.z_score)) * 7.5)), 2)
                    cleaned_rows.append(
                        CleanedQuote(
                            raw_quote_id=rid,
                            source_id=int(row.source_id),
                            route_id=int(row.route_id),
                            airline_id=int(row.airline_id),
                            observation_timestamp=row.observation_timestamp,
                            observation_date=row.observation_date,
                            departure_date=row.departure_date,
                            lead_days=int(row.lead_days),
                            booking_window=str(row.booking_window),
                            flight_number=str(row.flight_number),
                            currency="INR",
                            base_fare=float(row.base_fare),
                            taxes=float(row.taxes),
                            airline_charges=float(row.airline_charges),
                            other_mandatory_fees=float(row.other_mandatory_fees),
                            total_fare=float(row.total_fare),
                            quality_score=q_score,
                            is_synthetic=bool(row.is_synthetic),
                            cleaned_at=now_utc,
                        )
                    )

        if cleaned_rows:
            self.db.add_all(cleaned_rows)
        if excluded_rows:
            self.db.add_all(excluded_rows)

        chunk = 500
        for i in range(0, len(cleaned_ids), chunk):
            self.db.query(RawQuote).filter(RawQuote.id.in_(cleaned_ids[i : i + chunk])).update(
                {"processing_status": "cleaned"}, synchronize_session=False
            )
        for i in range(0, len(excluded_ids), chunk):
            self.db.query(RawQuote).filter(RawQuote.id.in_(excluded_ids[i : i + chunk])).update(
                {"processing_status": "excluded"}, synchronize_session=False
            )

        self.db.commit()
        total_processed = len(pending)
        cleaned_count = len(cleaned_rows)
        quality_pct = round((cleaned_count / total_processed) * 100.0, 2) if total_processed else 100.0
        return {
            "processed": total_processed,
            "cleaned": cleaned_count,
            "excluded": len(excluded_rows),
            "outliers_flagged": outlier_count,
            "quality_score": quality_pct,
        }

    def review_excluded_quote(
        self, excluded_id: int, decision: str, reviewer_id: int, notes: str = ""
    ) -> Dict:
        """Allow admin/analyst to approve an excluded outlier back into cleaned_quotes or confirm rejection."""
        ex = self.db.query(ExcludedQuote).filter(ExcludedQuote.id == excluded_id).first()
        if not ex:
            raise ValueError(f"Excluded quote {excluded_id} not found.")

        raw_q = ex.raw_quote
        ex.reviewed_by_id = reviewer_id
        ex.reviewed_at = datetime.now(timezone.utc)

        if decision == "approve":
            if raw_q.base_fare is None or raw_q.total_fare is None or raw_q.total_fare <= 0:
                raise ValueError("Cannot approve a quote with missing or non-positive fare values.")
            ex.review_status = "approved_override"
            if notes:
                ex.details = f"{ex.details} | Override note: {notes}"
            raw_q.processing_status = "cleaned"
            existing_cleaned = self.db.query(CleanedQuote).filter(CleanedQuote.raw_quote_id == raw_q.id).first()
            if not existing_cleaned:
                self.db.add(
                    CleanedQuote(
                        raw_quote_id=raw_q.id,
                        source_id=raw_q.source_id,
                        route_id=raw_q.route_id,
                        airline_id=raw_q.airline_id,
                        observation_timestamp=raw_q.observation_timestamp,
                        observation_date=raw_q.observation_date,
                        departure_date=raw_q.departure_date,
                        lead_days=raw_q.lead_days,
                        booking_window=raw_q.booking_window,
                        flight_number=raw_q.flight_number,
                        currency=raw_q.currency,
                        base_fare=float(raw_q.base_fare),
                        taxes=float(raw_q.taxes or 0.0),
                        airline_charges=float(raw_q.airline_charges or 0.0),
                        other_mandatory_fees=float(raw_q.other_mandatory_fees or 0.0),
                        total_fare=float(raw_q.total_fare),
                        quality_score=85.0,
                        is_synthetic=raw_q.is_synthetic,
                        approved_override=True,
                    )
                )
        else:
            ex.review_status = "confirmed_rejected"
            if notes:
                ex.details = f"{ex.details} | Rejection note: {notes}"
            raw_q.processing_status = "excluded"

        self.db.commit()
        return {"id": ex.id, "review_status": ex.review_status, "raw_quote_id": raw_q.id}
