# ---- API image -------------------------------------------------------------------
# Build:  docker build -t study-assistant-api:0.9 .
# Run:    docker run --rm -p 8000:8000 --env-file .env study-assistant-api:0.9
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 1) dependencies first: this layer is cached until requirements.txt changes
# TODO C1 (2 lines): copy requirements.txt and install it with pip --no-cache-dir
#   (keep this BEFORE copying the code, so Docker can reuse this layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) then our code and data (changes often)
COPY pyproject.toml ./
COPY src/ src/
COPY data/ data/
RUN pip install --no-cache-dir --no-deps .

# 3) do not run as root; /data holds the SQLite database (mount a volume there)
RUN useradd --create-home appuser && mkdir -p /data && chown appuser /data
USER appuser
ENV DATABASE_URL=sqlite:////data/assistant.db

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').status == 200 else 1)"

# TODO C2 (1 line): start uvicorn with assistant_api.main:create_app --factory on host 0.0.0.0, port 8000
#   CMD ["uvicorn", ...]
