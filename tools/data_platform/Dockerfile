FROM docker:29.6.1-cli AS docker-cli
FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3
COPY --from=docker-cli /usr/local/bin/docker /usr/local/bin/docker
WORKDIR /app
COPY tools/data_platform/requirements.lock /tmp/requirements.lock
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements.lock
COPY haido_core /app/haido_core
COPY config /app/config
COPY scraper/redact.py /app/scraper/redact.py
COPY tools/data_platform /app/tools/data_platform
ARG SOURCE_REVISION=workspace
ENV HAIDO_CODE_REVISION=$SOURCE_REVISION
ENV PYTHONUNBUFFERED=1 DBT_SEND_ANONYMOUS_USAGE_STATS=false
CMD ["python", "-m", "tools.data_platform.cli", "--help"]
