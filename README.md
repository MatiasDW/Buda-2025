#  Buda Portfolio API (Python + FastAPI)

Valúa un portafolio de criptomonedas en **CLP / COP / PEN** usando precios en tiempo real desde **Buda.com**.  
La API consulta los endpoints públicos de Buda:

- `/markets` → lista de pares disponibles  
- `/markets/{market}/ticker` → último precio (`last_price`)  

 Docs oficiales de Buda:  
- [EN](https://api.buda.com/en)  
- [ES](https://api.buda.com/)  

---

## Requerimientos

- Python 3.12+  
- Docker & Docker Compose (opcional, para despliegue)  
- Dependencias listadas en `requirements.txt`  

---

##  Ejecución local

###  Usando Python directamente
```bash
git clone https://github.com/<TU-USUARIO>/Buda-2025.git
cd Buda-2025

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

uvicorn src.app.main:app --reload --port 3000
```

Accede a la documentación interactiva:

Swagger UI → http://localhost:3000/docs

OpenAPI JSON → http://localhost:3000/openapi.json

---

## Usando Docker Compose
```bash
docker compose up --build -d
```

Esto levantará el servicio en el puerto 3000.  
Swagger estará disponible en http://localhost:3000/docs.

Para detenerlo:
```bash
docker compose down
```

---

## Endpoint principal

`POST /portfolio/value`

**Input (JSON):**
```json
{
  "portfolio": {
    "BTC": 0.5,
    "ETH": 2.0,
    "USDT": 1000
  },
  "fiat_currency": "CLP"
}
```

**Output (ejemplo):**
```json
{
  "fiat_currency": "CLP",
  "total_value": 123456789.0,
  "breakdown": {
    "BTC": {
      "qty": 0.5,
      "unit_price": 100000000.0,
      "route": ["btc-clp"],
      "value": 50000000.0
    },
    "ETH": {
      "qty": 2.0,
      "unit_price": 25000000.0,
      "route": ["eth-btc","btc-clp"],
      "value": 50000000.0
    }
  },
  "unpriced_assets": ["USDT"]
}
```

---

## Lógica de rutas

- **Directa** → Si existe el par ASSET-FIAT.  
- **Puente** → Si no existe directo, prueba vía:  
  - ASSET-BTC → BTC-FIAT  
  - ASSET-USDC → USDC-FIAT  

Si no existe ruta, el activo pasa a `unpriced_assets`.

---

## Tests

Los tests automatizados están en la carpeta `test/`.  
Para ejecutarlos:
```bash
docker compose run --rm \
  -e PYTHONPATH="/app:/app/src" \
  -v "$PWD/src:/app/src:ro" \
  -v "$PWD/test:/app/tests:ro" \
  api pytest -q
```

---

## Supuestos documentados

- Solo soporta monedas fiat: CLP, COP, PEN.  
- Se usan precios de Buda en tiempo real (`last_price`).  
- No se almacena ni persiste información de portafolios.  
- Solo activos con ruta directa o vía puente (BTC/USDC) son valorizados.  

---

## Extras incluidos

- Documentación OpenAPI generada automáticamente por FastAPI.  
- Despliegue vía Dockerfile en Render (zero-config).  
- Tests unitarios y de integración con pytest y responses.  

---

## Autor

Proyecto desarrollado por Matías Dávila (2025)
