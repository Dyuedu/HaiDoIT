# TDD: Bronze Parquet

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Test dùng `pyarrow.fs.LocalFileSystem` trên `tmp_path`, không cần MinIO. Môi trường test của scraper: Python 3.13 với `requirements-vps.txt`, `pytest`, `pyarrow`, `duckdb`.

Lệnh:

```text
cd scraper && python -m pytest tests/test_bronze.py -q
uv run pytest -q tests/deploy/test_gh363_bronze_daily.py
```

## Các hành vi

1. Lượt đầu ghi mọi dòng redacted vào `part-0` của snapshot; `line_no` liên tục; `payload` đúng nguyên dòng.
2. Watermark: lượt sau chỉ ghi dòng mới; chạy lại không có dòng mới thì không ghi; dòng mới trong cùng ngày thành `part-1`.
3. File redacted ngắn hơn watermark thì không ghi và báo `truncated`; nguồn khác vẫn chạy; thoát 1.
4. Listings: ghi seen file; không ghi lại khi không đổi; ghi part mới khi đổi.
5. Không đọc `data/raw`.
6. DuckDB đếm đúng theo `source`, `snapshot_id` từ hive partition.
7. Filesystem S3 dựng từ `HAIDO_LAKE_*`; thiếu endpoint thì báo lỗi rõ.
8. `daily.sh` chạy bronze sau ingest; bronze hỏng không đổi `BEAT_ONE`.

## RED (2026-12-04)

- `cd scraper && python -m pytest tests/test_bronze.py -q` → 1 error lúc nạp: `ModuleNotFoundError: No module named 'bronze'`.
- `uv run pytest -q tests/deploy/test_gh363_bronze_daily.py` → 3 failed: `daily.sh` chưa có `run pipeline.py bronze`, `requirements-vps.txt` chưa có `pyarrow`, CI chưa cài `duckdb`.

## GREEN (2026-12-04)

- `python -m pytest tests/test_bronze.py -q` → 11 passed. Cả suite scraper → 106 passed, 9 skipped (Python 3.13, pyarrow 26.0.1, duckdb 1.x).
- `uv run pytest -q tests/deploy` → 129 passed. `uv run pytest -q` → 1933 passed, 369 skipped.

## Kiểm thật với MinIO của #362 (2026-12-04)

Image scraper build từ `scraper/Dockerfile`, chạy trong mạng compose tạm, bằng key pipeline, trên bản sao `scraper/data/raw` và `scraper/data/seen`.

- `pipeline.py redact` rồi `bronze` cho snapshot `2026-11-20` → 8 nguồn `written` (topcv 3007 dòng, zalo 116, momo 40, careerlink 22, bốn nguồn còn lại mỗi nguồn 5), listings itviec 1; thoát 0. Cả bucket 5.8 MiB, 9 object.
- Chạy lại → mọi dòng `up_to_date`, không ghi gì, thoát 0.
- DuckDB qua S3 (`CREATE SECRET ... ENDPOINT 'lake:9000', URL_STYLE 'path'`) đếm theo `source`, `snapshot_id` khớp số dòng ở trên; `payload->>'$.salary'` của topcv đọc được.
- Ghi nhận: `create_dir` của pyarrow trên S3 để lại object rỗng làm dấu thư mục (`0B /`). Không ảnh hưởng tới đọc hay watermark, vì watermark chỉ đếm `part-*.parquet`.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #384 (2026-12-08)

Lý do: log VPS 05–08/12 báo `truncated` cho VietnamWorks mỗi đêm và cho Zalo ngày 08/12; Zalo 05–07/12 mất mà không báo lỗi vì file ghi lại giữ đúng số dòng. Watermark đếm dòng sai khi crawler ghi lại file. Chi tiết ở `specs/384-bronze-file-ghi-lai/`.

- RED: `python -m pytest tests/test_bronze.py -q` → 7 failed, 9 passed (test `test_file_ngan_hon_watermark_thi_khong_ghi` và `test_main_thoat_1_khi_co_nguon_bi_cat` được thay bằng hành vi mới).
- GREEN: `python -m pytest tests -q` → 113 passed, 9 skipped; `uv run pytest -q tests/deploy/test_gh363_bronze_daily.py` → 3 passed.

## Đợt 2026-12-10 (#391)

Lý do: lake chuyển sang GCS và bronze chạy trong Airflow.

- RED: `scraper: pytest tests/test_bronze.py` → 1 failed (`test_lake_gs_dung_gcs_va_bucket_tu_endpoint`: `Invalid S3 connection scheme 'gs'`).
- GREEN: `scraper: pytest tests` → 114 passed, 9 skipped; `tests/deploy/test_gh363_bronze_daily.py` → 1 passed (hai test về daily.sh đã bỏ). RED/GREEN: `specs/391-airflow-gcp/tdd.md`, đợt 2026-12-10.

## Đợt 2026-12-10 (#400)

Lý do: #400 sửa file chung với issue này (`deploy/daily.sh` thêm chế độ `step` cho DAG `haido_crawl` và đo RAM, `scraper/pipeline.py` thêm `crawl --strict`, `deploy/vps-deploy.sh` ghi `DOCKER_GID` và không tạo lại Airflow giữa lượt đêm, `deploy.yml` chép hai file crontab). Lượt `daily.sh` đầy đủ giữ nguyên thứ tự và lệnh. Hành vi và AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/400-crawl-tren-airflow/tdd.md`. GREEN: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped.
