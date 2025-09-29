from typing import Dict, List, Tuple, Optional
from app.interfaces.price_provider import PriceProvider

class MarketIndex:
    """
    Lightweight in-memory index to speed up 'pair exists?' checks.

    Why: We will query many assets; precomputing pairs avoids scanning lists
    repeatedly. Keeps responsibility separate from the service.
    """

    def __init__(self, pairs: List[Tuple[str, str]]):
        # Store pairs as uppercase tuples to enforce case-insensitive lookups
        self.pairs = {(b.upper(), q.upper()) for (b, q) in pairs}

    def has_pair(self, base: str, quote: str) -> bool:
        return (base.upper(), quote.upper()) in self.pairs

    @staticmethod
    def name(base: str, quote: str) -> str:
        # Shared naming convention used in responses for route transparency
        return f"{base.lower()}-{quote.lower()}"

class PricingService:
    """
    Application service for portfolio valuation.

    Responsibilities:
      - Decide routing strategy (direct pair vs. bridge)
      - Aggregate per-asset values and compute totals
      - Keep domain independent from HTTP and FastAPI

    Non-Responsibilities:
      - Input validation (handled by Pydantic layer)
      - HTTP error handling (except mapping provider errors)
      - Serialization (kept in the I/O layer)
    """

    def __init__(self, provider: PriceProvider):
        # DIP: depend on an interface, not on a concrete client
        self.provider = provider

    def _price_one(self, idx: MarketIndex, asset: str, fiat: str) -> Optional[Tuple[float, List[str]]]:
        """
        Compute unit price of ASSET in FIAT.

        Strategy:
          (1) Direct market ASSET-FIAT
          (2) Two-leg bridge via BTC (ASSET-BTC + BTC-FIAT)
          (3) Two-leg bridge via USDC (ASSET-USDC + USDC-FIAT)

        Returns:
          (unit_price, route)  or  None if no route exists.
        """
        A, F = asset.upper(), fiat.upper()

        # (1) Direct route
        if idx.has_pair(A, F):
            p = self.provider.last_price(A, F)
            return p, [MarketIndex.name(A, F)]

        # (2) Bridge via BTC
        if A != "BTC" and idx.has_pair(A, "BTC") and idx.has_pair("BTC", F):
            p1 = self.provider.last_price(A, "BTC")  # BTC per 1 ASSET
            p2 = self.provider.last_price("BTC", F)  # FIAT per 1 BTC
            return p1 * p2, [MarketIndex.name(A, "BTC"), MarketIndex.name("BTC", F)]

        # (3) Bridge via USDC
        if A != "USDC" and idx.has_pair(A, "USDC") and idx.has_pair("USDC", F):
            p1 = self.provider.last_price(A, "USDC")   # USDC per 1 ASSET
            p2 = self.provider.last_price("USDC", F)   # FIAT per 1 USDC
            return p1 * p2, [MarketIndex.name(A, "USDC"), MarketIndex.name("USDC", F)]

        # No route available
        return None

    def valuate(self, portfolio: Dict[str, float], fiat: str):
        """
        Calculate total valuation and per-asset breakdown.

        Rules:
          - Ignore non-positive quantities (defensive programming).
          - If an asset can't be priced, include it in 'unpriced_assets'
            but continue to process others (fail-open per asset).

        Returns:
          total_value (float), breakdown (dict), unpriced_assets (list)
        """
        pairs = self.provider.list_pairs()
        idx = MarketIndex(pairs)

        total = 0.0
        breakdown: Dict[str, Dict] = {}
        unpriced: List[str] = []

        for raw_sym, qty in (portfolio or {}).items():
            if not isinstance(qty, (int, float)) or qty <= 0:
                # Skip silently; I/O layer already performs basic validation
                continue

            asset = raw_sym.upper()
            priced = self._price_one(idx, asset, fiat)

            if priced is None:
                # No route => asset cannot be valued at this time
                unpriced.append(asset)
                continue

            unit, route = priced
            value = unit * float(qty)
            total += value
            breakdown[asset] = {
                "qty": float(qty),
                "unit_price": unit,
                "route": route,
                "value": value
            }

        return total, breakdown, unpriced
