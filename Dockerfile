FROM node:22-bookworm-slim AS build
WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web/ .
RUN npm run build

FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends libx11-6 libxext6 libxrender1 libgl1 libatomic1 libexpat1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && sumo --version && netconvert --version
COPY pulse/ pulse/
COPY data/ data/
RUN mkdir /opt/corridor && python -c "from pathlib import Path; from pulse.network import network; network(Path('/opt/corridor'))"
ENV CORRIDOR_NET=/opt/corridor/net.xml OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MALLOC_ARENA_MAX=2
COPY --from=build /web/dist web/dist
ENV DB_PATH=/tmp/cases.sqlite PORT=8010 PYTHONDONTWRITEBYTECODE=1
USER 10001
EXPOSE 8010
CMD ["sh", "-c", "exec uvicorn pulse.api:app --host 0.0.0.0 --port $PORT --workers 1 --limit-concurrency 40"]
