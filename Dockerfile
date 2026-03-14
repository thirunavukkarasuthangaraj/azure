# --- Build stage ---
FROM python:3.12-slim AS builder
WORKDIR /build
COPY app/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# --- Runtime stage (minimal attack surface) ---
FROM python:3.12-slim
WORKDIR /app

# Non-root user for security
RUN useradd -m -u 1001 appuser

COPY --from=builder /install /usr/local
COPY app/ .

USER appuser
EXPOSE 8080

CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "app:app"]
