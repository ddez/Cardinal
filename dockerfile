FROM python:3.15-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml .
COPY src/ src/
RUN pip install .

# Dossier de la base SQLite (volume partagé avec NocoDB)
RUN mkdir /data
VOLUME /data

ENTRYPOINT ["cardinal"]