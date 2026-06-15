FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Core deps first for layer caching.
COPY requirements.txt requirements-semantic.txt ./
RUN pip install -r requirements.txt

# Optionally bake in the semantic stack (heavy: pulls torch + a model later).
ARG INSTALL_SEMANTIC=0
RUN if [ "$INSTALL_SEMANTIC" = "1" ]; then pip install -r requirements-semantic.txt; fi

COPY . .

EXPOSE 8080
ENTRYPOINT ["./scripts/entrypoint.sh"]
