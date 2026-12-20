# syntax=docker/dockerfile:1

# llama.cpp runner. Weights are mounted at runtime; they are not copied in.
FROM debian:bookworm AS llama-build

ARG LLAMA_CPP_REF=v1.2.0

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        cmake \
        git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
RUN git clone --depth 1 --branch "${LLAMA_CPP_REF}" https://github.com/ggml-org/llama.cpp.git .

RUN cmake -S . -B build \
        -DCMAKE_BUILD_TYPE=Release \
        -DGGML_NATIVE=OFF \
        -DLLAMA_BUILD_TESTS=OFF \
        -DLLAMA_BUILD_EXAMPLES=OFF \
        -DLLAMA_BUILD_SERVER=ON \
    && cmake --build build -j "$(nproc)" --target llama-server \
    && mkdir -p /out \
    && cp build/bin/llama-server /out/ \
    && find build -name '*.so*' -exec cp -P {} /out/ \;

FROM debian:bookworm-slim AS llama

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        libgomp1 \
        libstdc++6 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=llama-build /out/ /usr/local/lib/entropi/
COPY backend/turn_payload.gbnf /opt/entropi/turn_payload.gbnf

ENV LD_LIBRARY_PATH=/usr/local/lib/entropi
RUN ln -s /usr/local/lib/entropi/llama-server /usr/local/bin/llama-server

EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=6 \
    CMD curl -fsS http://127.0.0.1:8080/health || exit 1

ENTRYPOINT ["llama-server"]
CMD ["-m", "/models/model.gguf", "--host", "0.0.0.0", "--port", "8080", "--grammar-file", "/opt/entropi/turn_payload.gbnf", "-n", "256"]

# FastAPI session API. Genre and canon files ship with the image; Chroma data is a volume.
FROM python:3.14-slim AS api

WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend /app/backend
COPY prompts /app/prompts

ENV PYTHONPATH=/app/backend
ENV PYTHONUNBUFFERED=1

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=6 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/')"

CMD ["uvicorn", "app:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
