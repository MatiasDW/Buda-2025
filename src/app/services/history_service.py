# Lightweight, file-based history persistence to avoid a DB dependency.
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import List, Dict, Any


@dataclass
class HistoryRecord:
    timestamp: str
    fiat_currency: str
    total_value: float
    breakdown: Dict[str, Dict[str, float]]  # {ASSET: {"qty": ..., "unit_price": ..., "value": ...}}


class HistoryStore:
    def __init__(self, path: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()

    def append(self, record: HistoryRecord) -> None:
        with self._lock:
            data = self._load_locked()
            data.append(record.__dict__)
            self._write_locked(data)

    def read_all(self) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._load_locked())

    # ---------------- Internals ----------------
    def _load_locked(self) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            content = self.path.read_text()
            parsed = json.loads(content or "[]")
            return parsed if isinstance(parsed, list) else []
        except Exception:
            return []

    def _write_locked(self, data: List[Dict[str, Any]]) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=True))
        tmp.replace(self.path)


def utc_now_iso() -> str:
    return datetime.utcnow().isoformat() + "Z"
