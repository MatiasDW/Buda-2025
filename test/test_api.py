import responses
from fastapi.testclient import TestClient
from src.app.main import app
from src.app.config import settings

client = TestClient(app)
BASE = settings.buda_base

def _markets_payload(pairs):
    # Helper to build a minimal /markets response
    return {"markets": [
        {"base_currency": b, "quote_currency": q, "name": f"{b.lower()}-{q.lower()}"}
        for (b, q) in pairs
    ]}

def _ticker_payload(price, quote):
    # Helper to mimic Buda's ticker shape: ["<number>", "<QUOTE>"]
    return {"ticker": {"last_price": [str(price), quote]}}

@responses.activate
def test_post_portfolio_value_happy_path():
    # Mock /markets with direct pairs
    responses.add(responses.GET, f"{BASE}/markets",
                  json=_markets_payload([("BTC","CLP"),("ETH","CLP"),("USDT","CLP")]),
                  status=200)

    # Mock tickers for each direct market
    responses.add(responses.GET, f"{BASE}/markets/btc-clp/ticker", json=_ticker_payload(100_000_000.0,"CLP"), status=200)
    responses.add(responses.GET, f"{BASE}/markets/eth-clp/ticker", json=_ticker_payload(2_000_000.0,"CLP"), status=200)
    responses.add(responses.GET, f"{BASE}/markets/usdt-clp/ticker", json=_ticker_payload(1000.0,"CLP"), status=200)

    payload = {"portfolio": {"BTC": 0.5, "ETH": 2, "USDT": 1000}, "fiat_currency": "CLP"}
    r = client.post("/portfolio/value", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["fiat_currency"] == "CLP"
    assert "BTC" in body["breakdown"]
    assert body["unpriced_assets"] == []

@responses.activate
def test_post_portfolio_value_bridge_and_unpriced():
    # Only FOO-BTC and BTC-CLP exist
    responses.add(responses.GET, f"{BASE}/markets",
                  json=_markets_payload([("FOO","BTC"),("BTC","CLP")]), status=200)
    responses.add(responses.GET, f"{BASE}/markets/foo-btc/ticker", json=_ticker_payload(0.01,"BTC"), status=200)
    responses.add(responses.GET, f"{BASE}/markets/btc-clp/ticker", json=_ticker_payload(100_000_000.0,"CLP"), status=200)

    payload = {"portfolio": {"FOO": 2, "BAR": 1}, "fiat_currency": "CLP"}
    r = client.post("/portfolio/value", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["breakdown"]["FOO"]["route"] == ["foo-btc", "btc-clp"]
    assert "BAR" in body["unpriced_assets"]
