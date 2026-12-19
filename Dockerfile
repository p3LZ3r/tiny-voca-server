FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg \
 && rm -rf /var/lib/apt/lists/*

ADD https://github.com/marselnenaj/tiny-voca-de/archive/refs/tags/v0.2.0.tar.gz /tmp/tv.tgz
ADD https://github.com/marselnenaj/tiny-voca-de/releases/download/v0.2.0/tiny-voca-de.onnx /models/tiny-voca-de.onnx
ADD https://github.com/marselnenaj/tiny-voca-de/releases/download/v0.2.0/tiny-voca-de.json /models/tiny-voca-de.json

RUN pip install --no-cache-dir fastapi "uvicorn[standard]" onnxruntime numpy espeakng-loader \
 && pip install --no-cache-dir --no-deps /tmp/tv.tgz \
 && tar xzf /tmp/tv.tgz -C /tmp \
 && cp /tmp/tiny-voca-de-0.2.0/src/tiny_voca/*.json "$(python -c 'import tiny_voca,os;print(os.path.dirname(tiny_voca.__file__))')/" \
 && rm -rf /tmp/tv.tgz /tmp/tiny-voca-de-0.2.0

WORKDIR /app
COPY app/main.py /app/main.py

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
