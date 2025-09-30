# src/app/services/pricing_service.py
from typing import Dict, List, Tuple, Optional, Iterable, Union, Any


class PricingService:
    """
    Compute the fiat value of a crypto portfolio.

    Compat layer:
      - list_pairs() may return:  List[Tuple[BASE, QUOTE]]  *or*  List["base-quote"]
      - price hop may be via:     last_price(base, quote)   *or*  get_last_price("base-quote")

    Policy:
      1) Direct:  ASSET -> FIAT
      2) Bridge:  ASSET -> BTC -> FIAT, then ASSET -> USDC -> FIAT
      If no route, the asset goes to unpriced_assets.

    Returns (total_value, breakdown, unpriced_assets)
      - breakdown keys are ASSET in UPPERCASE
      - route is a list of market ids in lowercase, e.g. ["foo-btc","btc-clp"]
    """

    BRIDGE_ASSETS: Tuple[str, str] = ("BTC", "USDC")

    def __init__(self, provider: Any):
        self.provider = provider  # duck-typed provider

    # ---------------- Public API ----------------

    def valuate(self, portfolio: Dict[str, float], fiat: str):
        fiat_u = (fiat or "").upper()
        markets = self._normalize_markets(self.provider.list_pairs())

        total_value: float = 0.0
        breakdown: Dict[str, Dict] = {}
        unpriced_assets: List[str] = []

        for symbol, qty in (portfolio or {}).items():
            asset = (symbol or "").upper()
            if qty is None or qty <= 0:
                continue

            route_pairs = self._find_route_pairs(asset, fiat_u, markets)
            if not route_pairs:
                unpriced_assets.append(asset)
                continue

            unit_price = self._price_along_pairs(route_pairs)
            value = unit_price * qty
            breakdown[asset] = {
                "qty": qty,
                "unit_price": unit_price,
                "route": [f"{b.lower()}-{q.lower()}" for (b, q) in route_pairs],
                "value": value,
            }
            total_value += value

        return total_value, breakdown, unpriced_assets

    # ------------- Internals: compat + routing -------------

    def _normalize_markets(
        self, pairs: Iterable[Union[str, Tuple[str, str]]]
    ) -> set[Tuple[str, str]]:
        """
        Accept either ("BASE","QUOTE") or "base-quote" and normalize to {("BASE","QUOTE"), ...}
        """
        norm: set[Tuple[str, str]] = set()
        for item in pairs or []:
            if isinstance(item, tuple) and len(item) == 2:
                b, q = str(item[0]).upper(), str(item[1]).upper()
                if b and q:
                    norm.add((b, q))
            elif isinstance(item, str) and "-" in item:
                b, q = item.split("-", 1)
                b, q = b.upper(), q.upper()
                if b and q:
                    norm.add((b, q))
        return norm

    def _find_route_pairs(
        self, asset: str, fiat: str, markets: set[Tuple[str, str]]
    ) -> Optional[List[Tuple[str, str]]]:
        a, f = asset.upper(), fiat.upper()

        # 1) Direct: existe en /markets o el ticker responde
        if self._pair_exists(a, f, markets):
            return [(a, f)]

        # 2) Puentes BTC/USDC: existe (a,bridge) y (bridge,f)
        for bridge in self.BRIDGE_ASSETS:
            b = bridge.upper()
            if self._pair_exists(a, b, markets) and self._pair_exists(b, f, markets):
                return [(a, b), (b, f)]

        return None

    def _pair_exists(self, base: str, quote: str, markets: set[Tuple[str, str]]) -> bool:
        """
        True si el par aparece en /markets (tuplas uppercase) **o**
        si el ticker responde (fallback robusto cuando /markets viene mínimo).
        """
        if (base, quote) in markets:
            return True
        # Fallback: probamos el ticker (no cachea; suficiente para la tarea/tests)
        try:
            # No guardamos el valor; sólo verificamos que exista el hop
            if hasattr(self.provider, "last_price"):
                _ = float(self.provider.last_price(base, quote))
            elif hasattr(self.provider, "get_last_price"):
                market = f"{base.lower()}-{quote.lower()}"
                _ = float(self.provider.get_last_price(market))
            else:
                return False
            return True
        except Exception:
            return False

    def _price_along_pairs(self, pairs: List[Tuple[str, str]]) -> float:
        """
        Multiplica los last prices a lo largo de la ruta usando lo que exponga el provider.
        """
        total = 1.0
        for base, quote in pairs:
            if hasattr(self.provider, "last_price"):
                hop = float(self.provider.last_price(base, quote))
            elif hasattr(self.provider, "get_last_price"):
                market = f"{base.lower()}-{quote.lower()}"
                hop = float(self.provider.get_last_price(market))
            else:
                raise RuntimeError("Provider lacks last_price/get_last_price")
            total *= hop
        return total
