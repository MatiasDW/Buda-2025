from typing import List, Tuple, Protocol

class PriceProvider(Protocol):
    """
    Abstraction for any market data provider.

    Dependency Inversion Principle:
    The domain (PricingService) depends on this interface, not on httpx or Buda.
    This enables easy testing and future providers without changing domain code.
    """

    def list_pairs(self) -> List[Tuple[str, str]]:
        """
        Returns available pairs as uppercase tuples, e.g. [("BTC","CLP"), ("ETH","BTC")].
        The provider is responsible for normalization and ensuring the contract.
        """

    def last_price(self, base: str, quote: str) -> float:
        """
        Returns the last traded price (float) for market BASE-QUOTE.
        Must raise an exception if the market is unavailable or malformed.
        """
