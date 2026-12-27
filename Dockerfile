FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=7860 \
    NEXORA_HOST=0.0.0.0

WORKDIR /app

COPY requirements-deploy.txt ./requirements-deploy.txt
RUN python -m pip install --no-cache-dir -r requirements-deploy.txt

RUN useradd --create-home --uid 10001 nexora
COPY --chown=nexora:nexora . .
USER nexora

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=8s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '7860') + '/api/config', timeout=5)"

CMD ["sh", "-c", "exec uvicorn web_server:app --host 0.0.0.0 --port ${PORT:-7860} --proxy-headers --forwarded-allow-ips='*'"]
