from fastapi import FastAPI, HTTPException
from .schemas import PortfolioInput, PortfolioResult, AssetBreakdown
from .clients.buda_client import BudaClient
from app.services.pricing_service import PricingService

app = FastAPI(
    title="Buda Portfolio API",
    version="1.0.0",
    description=(
        "Value a crypto portfolio in CLP/COP/PEN using Buda public markets. "
        "Docs: /docs (Swagger) and /openapi.json / Confluence Documentation"
    ),
)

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
        return PortfolioResult(
            fiat_currency=body.fiat_currency,
            total_value=total,
            breakdown=breakdown,
            unpriced_assets=unp,
        )
    except HTTPException:
        raise
    except Exception:
        # Avoid leaking stack traces; keep a concise, safe error message
        raise HTTPException(status_code=500, detail="Internal error.")
    finally:
        client.close()
