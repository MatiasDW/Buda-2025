# Buda Portfolio API (Python + FastAPI)

Valúa un portafolio cripto en **CLP/COP/PEN** usando precios en tiempo real de **Buda** (endpoints públicos `/markets` y `/markets/{market}/ticker`, `last_price`).  
Docs oficiales: **EN** https://api.buda.com/en/ · **ES** https://api.buda.com/  :contentReference[oaicite:2]{index=2}

## Run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.app.main:app --reload --port 3000
