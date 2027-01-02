FROM python:3.12-slim-bookworm AS builder
WORKDIR /src
COPY router.py router.py
COPY release.py release.py
COPY build_registry.py build_registry.py
COPY codec.py codec.py
COPY web/codec.js web/codec.js
COPY web/index.html web/index.html
COPY api/decode.py api/decode.py
COPY api/import.py api/import.py
COPY api/encode.py api/encode.py
COPY api/health.py api/health.py
COPY requirements-api.txt requirements-api.txt
COPY service.py service.py
COPY vercel.json vercel.json
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements-api.txt
RUN python build_registry.py && python release.py /release


FROM python:3.12-slim-bookworm AS api
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels pip install --no-cache-dir --no-index /wheels/*.whl
COPY --from=builder /release/ ./
COPY --from=builder /src/router.py ./
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=4s --retries=15 CMD ["python","-c","from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/health',timeout=3).read()"]
CMD ["python", "router.py"]
