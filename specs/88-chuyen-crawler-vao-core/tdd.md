# Red–Green

## RED 2026-12-06

pytest scraper/tests/test_gh88_core_crawl.py: lỗi thu thập vì haido_core.crawl chưa có base.

## GREEN cục bộ 2026-12-07

Các ca scraper đã qua 97 test với 9 ca cần DB nguồn được bỏ qua. Còn cần log quan sát trên VPS.

## RED và GREEN bàn giao image 2026-12-07

Kiểm thử deploy thiếu hai image trong matrix trước khi sửa (1 fail, 1 pass). Sau khi sửa, workflow kéo hai image cùng SHA và chỉ đổi tag crawler khi đã qua health check.

## GREEN trên prod 2026-12-10

Kiểm tra chỉ đọc trên VPS (`make_read_engine`), lý do: đóng #88 bằng bằng chứng prod thay cho log quan sát còn thiếu.

- AC1: `job_observations` có dòng mới mỗi ngày từ 2026-12-06 đến 2026-12-10 (2026-12-10: topcv 2110, careerlink 545, vietnamworks 540, itnavi 450, topdev 217, zalo 117, momo 34).
- AC2: `haido_core/crawl/polite.py` kiểm robots.txt trước mỗi request, chờ cố định, có trần request, dừng khi 403/429/captcha; User-Agent có email liên hệ từ `data_policy.json`.
- AC3: `pipeline_runs` ghi `success = false` kèm lỗi (itviec 2026-12-10 lỗi kết nối, vietnamworks 2026-12-07 lỗi 502) mà các nguồn khác cùng ngày và các snapshot trước vẫn nguyên. itnavi chạy thiếu tin 2026-12-07, 2026-12-08 theo dõi ở #296.

## Đợt 2026-12-10 (#400)

Lý do: #400 sửa file chung với issue này (`deploy/daily.sh` thêm chế độ `step` cho DAG `haido_crawl` và đo RAM, `scraper/pipeline.py` thêm `crawl --strict`, `deploy/vps-deploy.sh` ghi `DOCKER_GID` và không tạo lại Airflow giữa lượt đêm, `deploy.yml` chép hai file crontab). Lượt `daily.sh` đầy đủ giữ nguyên thứ tự và lệnh. Hành vi và AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/400-crawl-tren-airflow/tdd.md`. GREEN: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped.
