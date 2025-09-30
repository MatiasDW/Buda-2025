# src/app/clients/buda_client.py
from typing import List, Tuple, Optional
import requests
from ..config import settings

class BudaClient:
    """
    requests-based client so test doubles with 'responses' work.
    list_pairs() -> List[(BASE, QUOTE)]
    last_price(base, quote) -> float
    """

    def __init__(self, timeout: Optional[float] = None):
        self.session = requests.Session()
        self.timeout = timeout if timeout is not None else settings.http_timeout
        # Evita dobles slashes y calza con los mocks del test
        self.base = settings.buda_base.rstrip("/")

    def close(self) -> None:
        try:
            self.session.close()
        except Exception:
            pass

    def list_pairs(self) -> List[Tuple[str, str]]:
        r = self.session.get(f"{self.base}/markets", timeout=self.timeout)
        r.raise_for_status()
        data = r.json()
        pairs: List[Tuple[str, str]] = []
        for m in data.get("markets", []):
            b = str(m.get("base_currency", "")).upper()
            q = str(m.get("quote_currency", "")).upper()
            if b and q:
                pairs.append((b, q))
                continue
            mid = str(m.get("id", "")).strip()
            if "-" in mid:
                base, quote = mid.split("-", 1)
                base, quote = base.upper(), quote.upper()
                if base and quote:
                    pairs.append((base, quote))
        return pairs

    def last_price(self, base: str, quote: str) -> float:
        market = f"{base.lower()}-{quote.lower()}"
        r = self.session.get(f"{self.base}/markets/{market}/ticker", timeout=self.timeout)
        r.raise_for_status()
        data = r.json()
        last = (data.get("ticker") or {}).get("last_price", [None])[0]
        if last is None:
            raise RuntimeError(f"Unexpected ticker shape for {market}")
        return float(last)
