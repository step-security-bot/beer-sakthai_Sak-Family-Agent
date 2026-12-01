FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TMPDIR=/tmp

WORKDIR /app
RUN groupadd --gid 10002 runner \
    && useradd --no-create-home --shell /usr/sbin/nologin --uid 10002 --gid 10002 runner
# Fully resolved, hash-pinned lock (regenerate: see requirements.lock header).
COPY requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY server.py .
USER 10002:10002
ENTRYPOINT ["python", "/app/server.py"]
