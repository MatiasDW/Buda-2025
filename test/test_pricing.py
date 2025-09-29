from src.app.services.pricing_service import PricingService

class StubProvider:
    """
    Simple in-memory stub implementing the PriceProvider contract.
    Why: Fast unit tests w/o network and deterministic pricing.
    """
    def __init__(self, pairs, prices):
        self._pairs = pairs
        self._prices = prices

    def list_pairs(self):
        return self._pairs

    def last_price(self, base, quote):
        return self._prices[(base, quote)]

def test_direct_route():
    provider = StubProvider(
        pairs=[("BTC", "CLP")],
        prices={("BTC", "CLP"): 100_000_000.0}
    )
    svc = PricingService(provider)
    total, bd, unp = svc.valuate({"BTC": 0.5}, "CLP")
    assert round(total, 2) == 50_000_000.0
    assert bd["BTC"]["route"] == ["btc-clp"]
    assert unp == []

def test_bridge_via_btc():
    provider = StubProvider(
        pairs=[("FOO","BTC"), ("BTC","CLP")],
        prices={("FOO","BTC"): 0.01, ("BTC","CLP"): 100_000_000.0}
    )
    svc = PricingService(provider)
    total, bd, unp = svc.valuate({"FOO": 2}, "CLP")
    assert bd["FOO"]["route"] == ["foo-btc", "btc-clp"]
    assert total == 0.01 * 100_000_000.0 * 2

def test_unpriced_when_no_route():
    provider = StubProvider(pairs=[("BTC","CLP")], prices={("BTC","CLP"): 1.0})
    svc = PricingService(provider)
    total, bd, unp = svc.valuate({"BAR": 1}, "CLP")
    assert "BAR" in unp
