FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

# ffmpeg transcodes short videos in the worker.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY src ./src
RUN pip install .

COPY alembic.ini ./
COPY migrations ./migrations
COPY seeds ./seeds

RUN useradd --create-home --uid 10001 app \
    && mkdir -p /data/storage && chown app:app /data/storage
USER app

EXPOSE 8000
CMD ["uvicorn", "space_shape_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
