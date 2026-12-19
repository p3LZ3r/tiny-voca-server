FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg \
 && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir fastapi "uvicorn[standard]" onnxruntime numpy espeakng-loader \
 && pip install --no-cache-dir --no-deps "https://github.com/marselnenaj/tiny-voca-de/archive/refs/tags/v0.2.0.tar.gz"

ARG TINY_VOCA_TAG=v0.2.0
ADD https://github.com/marselnenaj/tiny-voca-de/releases/download/${TINY_VOCA_TAG}/tiny-voca-de.onnx /models/tiny-voca-de.onnx
ADD https://github.com/marselnenaj/tiny-voca-de/releases/download/${TINY_VOCA_TAG}/tiny-voca-de.json /models/tiny-voca-de.json

WORKDIR /app
COPY app/main.py /app/main.py

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
