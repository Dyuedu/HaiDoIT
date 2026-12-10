# Tasks: #391

Test đứng trước code.

- [x] T001 Test `scraper/tests/test_bronze.py::test_lake_gs_dung_gcs_va_bucket_tu_endpoint` (đỏ: `Invalid S3 connection scheme 'gs'`)
- [x] T002 `scraper/bronze.py` nhận `gs://`, import crawler muộn
- [x] T003 Test `spark/test_dedupe.py` 4 test (đỏ: `NotImplementedError`)
- [x] T004 `spark/dedupe.py` dùng `identity_key` của #100
- [x] T005 Test `tests/deploy/test_gh391_airflow.py` (đỏ 13/14)
- [x] T006 `deploy.yml`, `vps-deploy.sh`, `daily.sh`, `compose.scraper.yml`, `crontab.txt`, compose Airflow, `start-after-daily.sh`, callback DAG
- [x] T007 DAG `haido_daily`, `haido_backfill`, `haido_spark_dedupe`; dbt project; chạy thật trên VPS 09–10/12
- [x] T008 Terraform: hạ tầng `haido-data`, quyền bổ sung, state sang `gs://haido-data-tfstate`
- [x] T009 Sau merge: chuyển `/opt/haidoit/de-lab` sang `/opt/haidoit/airflow`, cài `deploy/crontab.txt`, đặt `AIRFLOW_IMAGE_TAG`
- [x] T010 Chép bronze trong silo sang `gs://haido-data-bronze/silo-archive/`, kiểm số object, rồi xóa volume `deploy_lake_data`
- [ ] T011 Đặt `HAIDO_ALERT_WEBHOOK` trong `/opt/haidoit/airflow/.env`: chủ dự án hoãn ngày 2026-12-10, chưa cần cảnh báo
