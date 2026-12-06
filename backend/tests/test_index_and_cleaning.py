from datetime import date

from app.database.session import SessionLocal
from app.index_engine.calculator import IndexCalculationEngine
from app.models.models import CleanedQuote, ExcludedQuote, NationalIndex, RawQuote
from app.scrapers.adapters import IndiGoAdapter, SyntheticDemoAdapter
from app.scrapers.base import SourceBlockedError


def test_route_weights_sum_to_one(client):
    db = SessionLocal()
    try:
        engine = IndexCalculationEngine(db)
        weights = engine.get_normalized_route_weights()
        assert len(weights) == 10
        assert abs(sum(weights.values()) - 1.0) < 1e-6
    finally:
        db.close()


def test_cleaning_preserves_excluded_audit_trail(client):
    db = SessionLocal()
    try:
        raw_count = db.query(RawQuote).count()
        cleaned_count = db.query(CleanedQuote).count()
        excluded_count = db.query(ExcludedQuote).count()
        assert raw_count > 0
        assert cleaned_count > 0
        # Every raw quote must be accounted for in cleaned + excluded
        assert cleaned_count + excluded_count == raw_count
        # Synthetic dataset injects anomalies, so excluded_count should be > 0
        assert excluded_count > 0
    finally:
        db.close()


def test_index_calculations_and_yoy_guard(client):
    db = SessionLocal()
    try:
        latest = db.query(NationalIndex).order_by(NationalIndex.index_date.desc()).first()
        assert latest is not None
        assert latest.index_arithmetic_inclusive > 50.0
        assert latest.index_arithmetic_exclusive > 50.0
        assert latest.index_geometric_inclusive > 50.0
        # 45 days history < 365 days => YoY must remain None
        assert latest.yoy_change_pct is None
    finally:
        db.close()


def test_synthetic_adapter_reproducibility():
    a = SyntheticDemoAdapter()
    q1 = a.collect_route_quotes("DEL-BOM", "DEL", "BOM", 1148, date(2026, 11, 1), ["1-3", "15-30"], ["6E", "AI"])
    q2 = a.collect_route_quotes("DEL-BOM", "DEL", "BOM", 1148, date(2026, 11, 1), ["1-3", "15-30"], ["6E", "AI"])
    assert len(q1) >= 4
    assert q1[0].total_fare == q2[0].total_fare
    assert all(q.is_synthetic for q in q1)


def test_live_adapter_refuses_to_fabricate_without_credentials():
    adapter = IndiGoAdapter()
    try:
        adapter.collect_route_quotes("DEL-BOM", "DEL", "BOM", 1148, date(2026, 11, 1), ["1-3"], ["6E"])
        assert False, "Expected SourceBlockedError when partner API is pending"
    except SourceBlockedError as exc:
        assert "pending" in str(exc).lower()

