# Implementation Plan: #400

**Spec**: `specs/400-crawl-tren-airflow/spec.md`

## Kiến trúc

```
01:45 cron: docker compose up -d (Airflow)                       chắc Airflow đang chạy
02:00 haido_crawl: snapshot → guard → crawl_<8 nguồn> → redact_ingest → warehouse → beat_two → backup → done
        mỗi task: bash /opt/haidoit/deploy/daily.sh step ...  →  docker compose run (socket host)
02:00 haido_daily: wait_daily (chờ "xong") → bronze_to_gcs → load_raw → dbt_build
Dự phòng: crontab.daily-sh.txt (01:50 stop, 02:00 daily.sh, 02:05 start-after-daily.sh) + pause haido_crawl
```

## File code

| File | Thay đổi |
|---|---|
| `deploy/daily.sh` | Thêm `step <bước>` (guard, crawl, redact-ingest, warehouse, beat-two, backup, done), `HAIDO_SNAPSHOT`, dry run, `mem_watch`; lượt đầy đủ giữ nguyên, thêm đo RAM bước trình duyệt; backup gom vào `run_backup` |
| `scraper/pipeline.py` | `crawl --strict`: thoát 1 khi một nguồn hỏng |
| `tools/data_platform/airflow/dags/haido_crawl.py` | DAG mới, tạo ở trạng thái pause |
| `tools/data_platform/airflow/compose.yml` | Scheduler: socket docker, `group_add` DOCKER_GID, `DOCKER_CONFIG`, mount `/opt/haidoit/deploy` (ro) và `/opt/haidoit/logs` cùng đường dẫn |
| `tools/data_platform/airflow/Dockerfile` | Chép `docker` và plugin `docker-compose` từ `docker:29-cli` |
| `deploy/vps-deploy.sh` | `set_env_var`; ghi `DOCKER_GID`; không `up -d` khi `daily.lock` bận |
| `deploy/crontab.txt`, `deploy/crontab.daily-sh.txt` | Mặc định Airflow; dự phòng là lịch cũ |
| `.github/workflows/deploy.yml` | Chép hai file crontab |
| `docs/data-platform/README.md`, `deploy/README.md` | Lịch đêm mới, cách chuyển qua lại |

## File test

| File | Nội dung |
|---|---|
| `tests/deploy/test_gh400_haido_crawl.py` | DAG, compose, image, cron, workflow; chạy `daily.sh step` với docker/flock giả; `deploy_airflow` |
| `scraper/tests/test_gh400_pipeline_strict.py` | `--strict` |
| `tests/deploy/test_gh391_airflow.py` | Test crontab của #391 đọc file dự phòng |

## Issue cũ đụng cùng file

#391 (AC2 đổi, xem spec), #107, #163, #232, #262, #273, #302, #336, #362, #363, #369, #398, #88, #89: hành vi và AC không đổi ngoài #391.
