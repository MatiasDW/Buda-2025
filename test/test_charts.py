from datetime import datetime, timedelta, timezone

from src.app.services.history_service import HistoryStore, HistoryRecord
from src.app.services.chart_service import ChartService


def test_chart_generation(tmp_path):
    store = HistoryStore(tmp_path / "history.json")
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    r1 = HistoryRecord(
        timestamp=base.isoformat().replace("+00:00", "Z"),
        fiat_currency="CLP",
        total_value=100.0,
        breakdown={"BTC": {"qty": 1.0, "unit_price": 100.0, "value": 100.0}},
    )
    r2 = HistoryRecord(
        timestamp=(base + timedelta(days=30)).isoformat().replace("+00:00", "Z"),
        fiat_currency="CLP",
        total_value=150.0,
        breakdown={"BTC": {"qty": 1.0, "unit_price": 150.0, "value": 150.0}},
    )
    store.append(r1)
    store.append(r2)

    svc = ChartService(store)
    history_b64, monthly_b64, points = svc.render_charts("CLP")

    assert history_b64 and monthly_b64
    assert len(points) == 2
    assert points[0]["total_value"] == 100.0

    asset_b64, asset_points = svc.render_asset_chart("CLP", "BTC")
    assert asset_b64
    assert len(asset_points) == 2
    assert asset_points[0]["unit_price"] == 100.0
