FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates   && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml /app/pyproject.toml
COPY badger_phd_hunter /app/badger_phd_hunter
COPY templates /app/templates

RUN pip install --no-cache-dir -U pip && pip install --no-cache-dir .

CMD ["python", "-m", "badger_phd_hunter.cli", "--help"]