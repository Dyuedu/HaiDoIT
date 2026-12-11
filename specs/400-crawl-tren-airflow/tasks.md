# Tasks: #400

Test đứng trước code.

- [x] T001 Test `tests/deploy/test_gh400_haido_crawl.py` (đỏ 21/23) và `scraper/tests/test_gh400_pipeline_strict.py` (đỏ 2/3)
- [x] T002 `daily.sh step`, `pipeline.py --strict`
- [x] T003 DAG `haido_crawl`, compose, Dockerfile, crontab, workflow, `vps-deploy.sh`
- [x] T004 Sửa test crontab của #391 sang file dự phòng
- [x] T005 Parse DAG bằng Airflow 3.4.0 thật trong scheduler trên VPS
- [x] T006 Sau merge và deploy: dry run `{"snapshot": "2099-01-01", "dry_run": true}` xanh
- [x] T007 Chuyển (10/12 17:42 giờ VN): `crontab /opt/haidoit/deploy/crontab.txt`, unpause `haido_crawl`
- [ ] T008 3 đêm: đọc `RAM: MemAvailable thap nhat`, `dmesg` không OOM; quyết giữ dag-processor; sau tuần đầu bỏ cờ dự phòng khỏi tài liệu nếu ổn
