# Red–Green

## RED 2026-12-06

pytest tests/deploy/test_fr45_s3_backup.py: lỗi thu thập vì chưa có module backup.

## GREEN cục bộ 2026-12-07

Hai test retention và giữ bản cũ khi upload lỗi đã qua. Cần xác minh bucket S3 thật và phục hồi ngoài VPS.

## Phục hồi PostgreSQL cục bộ 2026-12-07

pg_dump định dạng custom và pg_restore với schema haido trên database riêng hoàn tất. Bản phục hồi có 3 phiên, bằng số bản ghi của DB nguồn tại thời điểm dump. Còn cần xác minh thiết lập ngoài VPS trên bucket S3 thật.

## Đợt 2026-12-10 (#391)

Lý do: #391 sửa file chung với issue này (`deploy.yml`, `vps-deploy.sh`, `daily.sh`, `compose.scraper.yml` hoặc `.env.example`) để thêm Airflow và gỡ lake MinIO. Hành vi và AC của issue này không đổi, nên không có RED mới. GREEN: `uv run pytest -q` → 2923 passed, 559 skipped. RED/GREEN: `specs/391-airflow-gcp/tdd.md`, đợt 2026-12-10.

## Đợt 2026-12-10 (#400)

Lý do: #400 sửa file chung với issue này (`deploy/daily.sh` thêm chế độ `step` cho DAG `haido_crawl` và đo RAM, `scraper/pipeline.py` thêm `crawl --strict`, `deploy/vps-deploy.sh` ghi `DOCKER_GID` và không tạo lại Airflow giữa lượt đêm, `deploy.yml` chép hai file crontab). Lượt `daily.sh` đầy đủ giữ nguyên thứ tự và lệnh. Hành vi và AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/400-crawl-tren-airflow/tdd.md`. GREEN: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped.
