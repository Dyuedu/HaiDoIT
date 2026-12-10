# Data model: #400

Không đổi. Postgres, BigQuery, `data/seen`, `data/raw` giữ nguyên. Log ngày `/opt/haidoit/logs/daily-<ngày>.log` giữ định dạng (dòng `=== ... xong` cuối cùng); thêm dòng `RAM: MemAvailable thap nhat ...`. `.env` của Airflow thêm `DOCKER_GID` (do `vps-deploy.sh` ghi).
