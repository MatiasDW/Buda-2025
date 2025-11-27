import base64
import io
from collections import defaultdict
from datetime import datetime
from typing import List, Tuple, Dict, Any

import matplotlib

matplotlib.use("Agg")  # headless backend suitable for servers
import matplotlib.pyplot as plt

from .history_service import HistoryStore


class ChartService:
    """
    Builds PNG charts (base64) from stored valuations.
    - History chart: total value over time
    - Monthly chart: aggregated totals per month (YYYY-MM)
    """

    def __init__(self, store: HistoryStore):
        self.store = store

    def render_charts(
        self, fiat: str
    ) -> Tuple[str, str, List[Dict[str, Any]]]:
        parsed = self._load_total_series(fiat)
        history_b64 = self._history_chart(parsed, fiat)
        monthly_b64 = self._monthly_chart(parsed, fiat)
        points = [{"timestamp": p["timestamp"], "total_value": p["total_value"]} for p in parsed]
        return history_b64, monthly_b64, points

    def render_asset_chart(
        self, fiat: str, asset: str
    ) -> Tuple[str, List[Dict[str, Any]]]:
        asset_u = asset.upper()
        records = [
            r for r in self.store.read_all()
            if r.get("fiat_currency", "").upper() == fiat.upper()
        ]
        series = []
        for r in records:
            ts = r.get("timestamp")
            bd = r.get("breakdown") or {}
            if not ts or asset_u not in bd:
                continue
            try:
                dt = self._parse_ts(ts)
                entry = bd[asset_u]
                series.append({
                    "timestamp": ts,
                    "dt": dt,
                    "unit_price": float(entry.get("unit_price", 0.0)),
                    "qty": float(entry.get("qty", 0.0)),
                    "value": float(entry.get("value", 0.0)),
                })
            except Exception:
                continue
        if not series:
            raise ValueError(f"No history for asset {asset_u} in {fiat}.")
        series.sort(key=lambda x: x["dt"])
        chart_b64 = self._asset_chart(series, fiat, asset_u)
        points = [{"timestamp": s["timestamp"], "unit_price": s["unit_price"], "qty": s["qty"], "value": s["value"]} for s in series]
        return chart_b64, points

    # ---------------- Chart builders ----------------
    def _history_chart(self, parsed: List[Dict[str, Any]], fiat: str) -> str:
        times = [p["dt"] for p in parsed]
        totals = [p["total_value"] for p in parsed]

        fig, ax = plt.subplots(figsize=(7, 3))
        ax.plot(times, totals, marker="o", color="#1f77b4", linewidth=2)
        ax.set_title(f"Portfolio History ({fiat})")
        ax.set_ylabel(f"Value ({fiat})")
        ax.grid(True, linestyle="--", alpha=0.4)
        fig.autofmt_xdate()
        return self._fig_to_base64(fig)

    def _monthly_chart(self, parsed: List[Dict[str, Any]], fiat: str) -> str:
        buckets: Dict[str, float] = defaultdict(float)
        for p in parsed:
            label = p["dt"].strftime("%Y-%m")
            buckets[label] += p["total_value"]

        labels = sorted(buckets.keys())
        values = [buckets[l] for l in labels]

        fig, ax = plt.subplots(figsize=(7, 3))
        ax.bar(labels, values, color="#ff7f0e")
        ax.set_title(f"Monthly Total ({fiat})")
        ax.set_ylabel(f"Sum ({fiat})")
        ax.tick_params(axis="x", rotation=45)
        ax.grid(True, axis="y", linestyle="--", alpha=0.4)
        fig.tight_layout()
        return self._fig_to_base64(fig)

    def _asset_chart(self, parsed: List[Dict[str, Any]], fiat: str, asset: str) -> str:
        times = [p["dt"] for p in parsed]
        prices = [p["unit_price"] for p in parsed]

        fig, ax = plt.subplots(figsize=(7, 3))
        ax.plot(times, prices, marker="o", color="#2ca02c", linewidth=2)
        ax.set_title(f"{asset} unit price ({fiat})")
        ax.set_ylabel(f"Price in {fiat}")
        ax.grid(True, linestyle="--", alpha=0.4)
        fig.autofmt_xdate()
        return self._fig_to_base64(fig)

    # ---------------- Helpers ----------------
    def _fig_to_base64(self, fig) -> str:
        buf = io.BytesIO()
        fig.tight_layout()
        fig.savefig(buf, format="png")
        plt.close(fig)
        buf.seek(0)
        return base64.b64encode(buf.read()).decode("ascii")

    def _parse_ts(self, value: str) -> datetime:
        # Accept ISO strings with trailing Z or offset-less formats
        cleaned = value.rstrip("Z")
        try:
            return datetime.fromisoformat(cleaned)
        except Exception:
            return datetime.utcnow()

    def _load_total_series(self, fiat: str) -> List[Dict[str, Any]]:
        records = [
            r for r in self.store.read_all()
            if r.get("fiat_currency", "").upper() == fiat.upper()
        ]
        if not records:
            raise ValueError(f"No history available for {fiat}.")

        parsed = [
            {
                "timestamp": r["timestamp"],
                "dt": self._parse_ts(r["timestamp"]),
                "total_value": float(r["total_value"]),
            }
            for r in records
            if "timestamp" in r and "total_value" in r
        ]
        parsed.sort(key=lambda x: x["dt"])
        return parsed
