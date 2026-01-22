# Project             :   Screenipy Multi-Market with Database Caching
# Author              :   Pranjal Joshi (Enhanced for Multi-Market)
# Created             :   17/08/2023
# Updated             :   January 2026
# Description         :   Dockerfile to build Screeni-py image with PostgreSQL and Redis support

FROM python:3.11.6-slim-bookworm AS base

ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    git vim nano wget curl \
    gcc g++ \
    postgresql-client \
    redis-tools \
    libpq-dev \
    libta-lib0 libta-lib-dev \
    build-essential && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/* 

ENV LANG=C.UTF-8 \
    PYTHONUNBUFFERED=TRUE \
    PYTHONDONTWRITEBYTECODE=TRUE \
    SCREENIPY_DOCKER=TRUE \
    SCREENIPY_GUI=FALSE \
    PATH=/opt/program:/venv/bin:$PATH \
    PYTHONPATH=/opt/program/src

##############
# Build Phase
##############
FROM base AS build

ARG PIP_DISABLE_PIP_VERSION_CHECK=1
ARG PIP_NO_CACHE_DIR=1

WORKDIR /opt/program

RUN python3 -m venv /venv
ENV PATH=/venv/bin:$PATH

COPY requirements.txt .

RUN --mount=type=cache,target=/root/.cache/pip pip3 install -r requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip pip3 install --no-deps advanced-ta

##############
# Package Phase
##############
FROM base AS app

COPY --from=build /venv /venv
ENV PATH=/venv/bin:$PATH

WORKDIR /opt/program

# Create necessary directories / Notwendige Verzeichnisse erstellen
RUN mkdir -p /opt/program/data /opt/program/logs /opt/program/data/backup

COPY . .

RUN chmod +x ./*

# Add healthcheck / Healthcheck hinzufügen
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import sys; sys.exit(0)" || exit 1

# Create entrypoint script / Entrypoint-Skript erstellen
RUN echo '#!/bin/bash\n\
set -e\n\
echo "Initializing Screenipy..."\n\
python docker_init.py\n\
if [ $? -eq 0 ]; then\n\
    echo "Starting application..."\n\
    exec "$@"\n\
else\n\
    echo "Initialization failed!"\n\
    exit 1\n\
fi' > /entrypoint.sh && chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["python", "screenipy.py", "--market", "us"]
EXPOSE 8000

EXPOSE 8501

HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health

WORKDIR /opt/program/src

ENTRYPOINT ["streamlit", "run", "streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
# ENTRYPOINT ["tail", "-f", "/dev/null"]
