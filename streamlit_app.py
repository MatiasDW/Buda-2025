import base64
import os

import requests
import streamlit as st

# Default to env var so Docker compose can set API_BASE=http://api:3000
DEFAULT_API = os.getenv("API_BASE", "http://localhost:3000")

st.set_page_config(page_title="Buda Portfolio Charts", layout="centered")
st.title("Buda Portfolio Charts")
st.caption("Preview of what Flutter would consume (pre-rendered PNGs + raw series).")

api_base = st.text_input("API base URL", value=DEFAULT_API, help="FastAPI server base URL.")
fiat = st.selectbox("Fiat currency", ["CLP", "COP", "PEN"], index=0)
asset = st.text_input("Asset (para ver comportamiento por activo, ej: BTC)", value="BTC")

def fetch_charts():
    url = f"{api_base.rstrip('/')}/portfolio/charts"
    try:
        r = requests.get(url, params={"fiat_currency": fiat}, timeout=10)
        if r.status_code == 404:
            st.warning(f"Sin datos de historial para {fiat}. Ejecuta algunas valuaciones primero.")
            return None
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        st.error(f"No se pudo consultar la API: {exc}")
        return None

if st.button("Obtener gráficas"):
    data = fetch_charts()
    if data:
        st.subheader("PNG prerenderizados (base64)")
        st.image(base64.b64decode(data["history_chart_png_base64"]), caption="Histórico total")
        st.image(base64.b64decode(data["monthly_chart_png_base64"]), caption="Total mensual")

        st.subheader("Serie cruda")
        st.json(data.get("series", []))
        st.caption("Flutter puede usar directamente los PNG en base64 o la serie para graficar.")

if st.button("Obtener gráfica por activo"):
    url = f"{api_base.rstrip('/')}/portfolio/asset-chart"
    try:
        r = requests.get(url, params={"fiat_currency": fiat, "asset": asset}, timeout=10)
        if r.status_code == 404:
            st.warning(r.json().get("detail", "Sin datos para ese activo."))
        else:
            r.raise_for_status()
            data = r.json()
            st.subheader(f"{asset.upper()} unit price ({fiat})")
            st.image(base64.b64decode(data["asset_chart_png_base64"]), caption=f"{asset.upper()} en {fiat}")
            st.subheader("Serie cruda del activo")
            st.json(data.get("series", []))
    except Exception as exc:
        st.error(f"No se pudo consultar la API: {exc}")

st.divider()
st.markdown(
    "Tip: si aún no tienes historial, haz llamadas a `POST /portfolio/value` con la app en marcha. "
    "Cada valuación se guarda en `data/history.json` y luego aparece aquí."
)
