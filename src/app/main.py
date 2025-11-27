from fastapi import FastAPI, HTTPException, Query
from .schemas import PortfolioInput, PortfolioResult, AssetBreakdown, ChartResponse, AssetChartResponse
from .clients.buda_client import BudaClient
from app.services.pricing_service import PricingService
from app.services.history_service import HistoryStore, HistoryRecord, utc_now_iso
from app.services.chart_service import ChartService
from app.config import settings

app = FastAPI(
    title="Buda Portfolio API",
    version="1.0.0",
    description=(
        "Value a crypto portfolio in CLP/COP/PEN using Buda public markets. "
        "Docs: /docs (Swagger) and /openapi.json / Confluence Documentation"
    ),
)

# Shared singletons to avoid reopening files on every request
_history_store = HistoryStore(settings.history_path)
_chart_service = ChartService(_history_store)


@app.post("/portfolio/value", response_model=PortfolioResult) #Validate input and output with Pydantic, Delagates buisness logi to domain layer, Maps out to pydantic models.
def post_portfolio_value(body: PortfolioInput):
    """
    HTTP façade: validate input (Pydantic), delegate to domain, and map response.

    Design choices:
      - Keep the BudaClient lifecycle short (created/closed per request). This is
        simpler and safe for the task scope; can be optimized with DI/lifetime later.
      - Translate domain output to Pydantic models to guarantee a stable contract.
    """                                                        #façade Encapsulates complexity, decouples layers, enables isolated testing, and applies SRP and DIP by keeping the façade focused and dependent on abstractions.
    client = BudaClient()
    try:
        service = PricingService(client)
        total, bd, unp = service.valuate(body.portfolio, body.fiat_currency)      #Delegates buisness logic to domain layer

        if not bd and not unp:
            # Defensive: empty or invalid portfolio; return 400 for client correction
            raise HTTPException(status_code=400, detail="Empty or invalid portfolio.")

        breakdown = {k: AssetBreakdown(**v) for k, v in bd.items()}  #Map domain dict to Pydantic models
        result = PortfolioResult(
            fiat_currency=body.fiat_currency,
            total_value=total,
            breakdown=breakdown,
            unpriced_assets=unp,
        )
        # Persist minimal history to enable chart rendering without a DB
        try:
            record = HistoryRecord(
                timestamp=utc_now_iso(),
                fiat_currency=body.fiat_currency,
                total_value=total,
                breakdown={k: {
                    "qty": v["qty"],
                    "unit_price": v["unit_price"],
                    "value": v["value"],
                } for k, v in bd.items()},
            )
            _history_store.append(record)
        except Exception:
            # Do not fail the request if persistence fails
            pass
        return result
    except HTTPException:
        raise
    except Exception:
        # Avoid leaking stack traces; keep a concise, safe error message
        raise HTTPException(status_code=500, detail="Internal error.")
    finally:
        client.close()


@app.get("/portfolio/charts", response_model=ChartResponse)
def get_portfolio_charts(
    fiat_currency: str = Query("CLP", description="Fiat to render charts for (CLP|COP|PEN)")
):
    fiat = fiat_currency.upper()
    try:
        history_b64, monthly_b64, points = _chart_service.render_charts(fiat)
        return ChartResponse(
            fiat_currency=fiat,
            history_chart_png_base64=history_b64,
            monthly_chart_png_base64=monthly_b64,
            series=points,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Internal error.")


@app.get("/portfolio/asset-chart", response_model=AssetChartResponse)
def get_asset_chart(
    asset: str = Query(..., description="Asset symbol, e.g., BTC"),
    fiat_currency: str = Query("CLP", description="Fiat to render charts for (CLP|COP|PEN)")
):
    fiat = fiat_currency.upper()
    try:
        chart_b64, points = _chart_service.render_asset_chart(fiat, asset)
        return AssetChartResponse(
            fiat_currency=fiat,
            asset=asset.upper(),
            asset_chart_png_base64=chart_b64,
            series=points,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Internal error.")
