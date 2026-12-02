# Installation des dépendances
FROM python:3.12-slim AS build

WORKDIR /app

COPY requirements.txt .

RUN pip install --prefix=/install -r requirements.txt


# Image finale
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --only-upgrade libzstd1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Récupération des dépendances
COPY --from=build /install /usr/local

# Copie de l'application
COPY app/ ./app/
COPY wsgi.py .

# Configuration des variables
ARG APP_VERSION
ENV APP_VERSION=${APP_VERSION}
ENV VINCITASKS_DB=/tmp/vincitasks.db

# Création de l'utilisateur non root
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser
USER appuser

# Port utilisé
EXPOSE 8000

# Vérification de l'état de l'application
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Démarrage de l'application
CMD ["gunicorn", "-b", "0.0.0.0:8000", "wsgi:app"]