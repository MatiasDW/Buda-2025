# ---------- Builder stage: build wheels to leverage Docker cache
FROM python:3.12-slim AS builder

# (Opcional) compilar deps que lo requieran
RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Instala dependencias en una capa cacheable
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip wheel --wheel-dir /wheels -r requirements.txt


# ---------- Runtime stage: minimal image to run the app
FROM python:3.12-slim AS runtime

# Buenas prácticas de runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=3000 \
    PYTHONPATH=/app/src

# Usuario no-root por seguridad
RUN useradd -m appuser

WORKDIR /app

# Instala deps desde las wheels del builder (rápido y sin toolchain)
COPY --from=builder /wheels /wheels
COPY --from=builder /app/requirements.txt .
RUN pip install --no-cache-dir --find-links=/wheels -r requirements.txt \
    && rm -rf /wheels

# Copia el código fuente
# Estructura esperada en el contexto:
# /src/app/main.py, /src/app/clients/..., /src/app/services/..., etc.
COPY src ./src
COPY streamlit_app.py ./streamlit_app.py
COPY README.md ./README.md

# Copy tests into the image
COPY test ./tests
# Ensure appuser can write under /app (pytest cache, history data, etc.)
RUN mkdir -p /app/data && chown -R appuser:appuser /app

# Cambia a usuario no-root
USER appuser

# Expone el puerto de la app
EXPOSE 3000 8501

# Ejecuta Uvicorn apuntando al módulo ASGI "app.main:app"
# (FastAPI + Uvicorn; /docs y /redoc vienen incluidos automáticamente)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]
