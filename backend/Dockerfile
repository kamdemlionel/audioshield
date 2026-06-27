# syntax=docker/dockerfile:1
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# System deps for librosa/soundfile audio decoding
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg libsndfile1 build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install CPU torch first (smaller, deterministic) then the rest
COPY requirements.txt .
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch==2.3.1 || true
RUN pip install -r requirements.txt

COPY app ./app

RUN mkdir -p /app/uploads /app/weights

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
