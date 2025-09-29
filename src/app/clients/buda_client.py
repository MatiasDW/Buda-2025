from typing import List, Tuple
import httpx
from ..config import settings

class BudaClient:
    """
    Concrete PriceProvider implementation using Buda public API.
    Public docs: /markets (list pairs) and /markets/{market}/ticker (last_price).
    Examples: https://api.buda.com/en/ (EN) | https://api.buda.com/ (ES)
    These endpoints are public and require no authentication.  ──> last_price is used. 
    :contentReference[oaicite:1]{index=1}
    """

    def __init__(self, timeout: float = None, retries: int = None): #
        # Use httpx with built-in retry-capable transport.
        transport = httpx.HTTPTransport(retries=retries or settings.http_retries)
        self.client = httpx.Client(timeout=timeout or settings.http_timeout, transport=transport)
        self.base = settings.buda_base

    def close(self) -> None: 
        """Close underlying HTTP resources (important in short-lived usage)."""
        self.client.close()

    def list_pairs(self) -> List[Tuple[str, str]]:
        """
        Fetch /markets and normalize to uppercase (BASE, QUOTE) tuples.

        Why: Domain wants a simple list of pairs, independent from raw JSON shape.
        """
        r = self.client.get(f"{self.base}/markets")
        if r.status_code != 200:
            raise RuntimeError(f"Failed to fetch /markets ({r.status_code})")
        data = r.json()
        pairs: List[Tuple[str, str]] = []
        for m in data.get("markets", []):
            b = str(m.get("base_currency", "")).upper()
            q = str(m.get("quote_currency", "")).upper()
            if b and q:
                pairs.append((b, q))
        return pairs

    def last_price(self, base: str, quote: str) -> float:
        """
        Fetch /markets/{market}/ticker and parse ticker.last_price[0] as float.

        Why: Buda returns last_price as ["<string-number>", "<QUOTE>"]. We only
        need the numeric component for valuation. Validate shape and convert.
        """
        market = f"{base.lower()}-{quote.lower()}"
        r = self.client.get(f"{self.base}/markets/{market}/ticker")
        if r.status_code != 200:
            raise RuntimeError(f"Ticker unavailable for {market} ({r.status_code})")
        data = r.json()
        last = (data.get("ticker") or {}).get("last_price", [None])[0]
        if last is None:
            raise RuntimeError(f"Unexpected ticker shape for {market}")
        try:
            return float(last)
        except ValueError as e:
            raise RuntimeError(f"Invalid last_price in {market}: {last}") from e
