FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install CPU-only PyTorch first to keep the container image lean
RUN pip install --upgrade pip && \
    pip install --index-url https://download.pytorch.org/whl/cpu torch>=2.2.0

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
COPY checkpoints ./checkpoints
COPY results ./results

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.api.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
