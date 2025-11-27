from typing import Dict, List
from pydantic import BaseModel, Field, field_validator

SUPPORTED_FIAT = {"CLP", "COP", "PEN"}

class HistoryPoint(BaseModel):
    timestamp: str
    total_value: float
class AssetPoint(BaseModel):
    timestamp: str
    unit_price: float
    qty: float
    value: float

class AssetChartResponse(BaseModel):
    fiat_currency: str
    asset: str
    asset_chart_png_base64: str
    series: List[AssetPoint]

class PortfolioInput(BaseModel):
    """
    HTTP request body for the valuation endpoint.

    Why: This is the external contract (I/O boundary). We validate early to
    keep the domain logic free from HTTP concerns and malformed inputs.
    """
    portfolio: Dict[str, float] = Field(..., description="Map from SYMBOL to quantity") 
    fiat_currency: str = Field(..., description="Target fiat (CLP|COP|PEN)") 

    @field_validator("fiat_currency")  #defines a validator for the field fiat_currency
    @classmethod
    def validate_fiat(cls, v: str) -> str:
        # Normalize to uppercase and restrict to the expected set
        up = v.upper()
        if up not in SUPPORTED_FIAT:
            # Keep errors explicit so the client immediately knows what's wrong
            raise ValueError("fiat_currency must be one of: CLP, COP, PEN.")
        return up

class AssetBreakdown(BaseModel): #asset breakdown model
    """
    Per-asset valuation details so clients can audit how totals were computed.
    """
    qty: float
    unit_price: float
    route: List[str]   # e.g., ["eth-clp"] or ["foo-btc", "btc-clp"]
    value: float

class PortfolioResult(BaseModel): #portfolio result model
    """
    Stable output schema; avoid leaking internal structures (e.g., httpx responses).
    """
    fiat_currency: str
    total_value: float
    breakdown: Dict[str, AssetBreakdown]
    unpriced_assets: List[str]

class ChartResponse(BaseModel):
    fiat_currency: str
    history_chart_png_base64: str
    monthly_chart_png_base64: str
    series: List[HistoryPoint]
