FROM apache/airflow:slim-3.4.0-python3.12
# Chỉ thêm driver Postgres và thư viện GCP (không cài lại Airflow) để image nhỏ: đĩa VPS 33 GB.
# Phiên bản theo constraints chính thức của Airflow 3.4.0.
RUN pip install --no-cache-dir asyncpg psycopg2-binary google-cloud-bigquery google-cloud-storage pyarrow \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.12.txt"
# docker CLI + compose: DAG haido_crawl chạy crawler bằng compose.scraper.yml qua socket của host (#400).
COPY --from=docker:29-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker:29-cli /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose
# dbt ở venv riêng để không đụng dependency của Airflow.
USER root
RUN python -m venv /opt/dbt \
 && /opt/dbt/bin/pip install --no-cache-dir "dbt-core>=1.10,<2" "dbt-bigquery>=1.10,<2" \
 && find /opt/dbt -name "__pycache__" -prune -exec rm -rf {} + \
 && chmod -R a+rX /opt/dbt
USER airflow
