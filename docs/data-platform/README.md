# Data platform — #382

Triển khai học tập bằng dữ liệu HaiDoIT, chuyển giao có điều kiện. Issue: https://github.com/Dyuedu/HaiDoIT/issues/382. Nhánh `feat/382-cloud-data-platform`.

## Kiến trúc đã có trong code

```mermaid
flowchart LR
    C[Python crawlers] --> R[Redact và freeze batch]
    R --> B[GCS bronze + manifest]
    B --> S[PySpark facts / extraction / members]
    S --> D[Python domain bridge]
    D --> Q[BigQuery run inputs]
    Q --> T[dbt models + parity tests]
    T --> V[Validated artifact]
    V --> P[Atomic PostgreSQL publisher]
    P --> A[API hiện tại]
    B --> RAW[BigQuery raw events / source runs]
```

Cron trên VPS chạy worker `capture`/`export` (VPS 2 vCPU/3,8 GB không đủ cho Airflow); GitHub Actions chạy `load`, `build`, `publish` và replay qua `tools/data_platform/runner.py`. Spark chỉ chạy khi bật tay. Source crawler dùng image scraper hiện có. Spark local và serverless dùng cùng DataFrame transform. Kafka chỉ nằm trong [ADR streaming](kafka.md).

**Phân công transformation:** PySpark chuẩn hóa và chọn bản ghi cho extraction, giữ toàn bộ facts và membership. Python tái sử dụng classifier, lifecycle, clustering thống kê và quy tắc cửa sổ đã được kiểm thử trong `haido_core`. dbt tự tính skill mart bằng SQL; các marts còn lại nhận kết quả domain và được kiểm tra trước serving. Đây là lựa chọn tương thích cho đợt đầu, không phải viết lại toàn bộ nghiệp vụ bằng SQL.

## Trạng thái và bằng chứng

Xem [verification.md](verification.md) để phân biệt test đã chạy với cloud/pilot/cutover chưa chạy. Không có scheduler hoặc publisher production nào được bật bởi việc thêm code này.

## Bài lab 1 — bronze, retry, truy vết và SQL

Lý thuyết: object storage bất biến, write-then-commit, khóa tự nhiên và delivery at-least-once. `event_id` khử retry; `posting_id` giữ danh tính; observation ngày khác vẫn là dữ kiện mới.

PowerShell, từ gốc repo:

```powershell
uv venv --python 3.13 tools/data_platform/.venv
uv pip install --python tools/data_platform/.venv/Scripts/python.exe -r tools/data_platform/requirements-test.txt
tools/data_platform/.venv/Scripts/python.exe -m tools.data_platform.cli lab --output tools/data_platform/.local/my-lab
```

Linux dùng `tools/data_platform/.venv/bin/python`. Kết quả gồm bronze Parquet, manifest, bundle, DuckDB warehouse, dbt run results, manifest/catalog và trang lineage. File fixture dùng hostname `.example`, không crawl website thật.

Hoàn thành khi: mở manifest, tra event từ bundle về Parquet, chạy lab lần hai và thấy không tăng event; `dbt build` thành công; cố sửa `raw.expected_skill_rates` làm test parity thất bại. Không gọi số lần lab này là benchmark production.

## Bài lab 2 — replay lịch sử

```powershell
tools/data_platform/.venv/Scripts/python.exe -m tools.data_platform.cli replay --root tools/data_platform/.local/my-lab/lake --start 2026-12-08 --end 2026-12-08 --output tools/data_platform/.local/replayed --duckdb
```

Replay không gọi crawler. Ngày thiếu manifest bị từ chối. Chạy bằng image/config của lần xử lý cần tái hiện; khi thay quy tắc nghiệp vụ, kết quả candidate có thể khác và không được ghi đè snapshot đã chốt.

## Bài lab 3 — PySpark và shuffle

```powershell
docker run --rm --user root --mount "type=bind,source=${PWD},target=/workspace,readonly" --workdir /workspace --entrypoint python3 apache/spark:4.0.1 tools/data_platform/tests/spark_container.py
tools/data_platform/.venv/Scripts/python.exe -m tools.data_platform.benchmark --rows 10000 --seed 382 --output tools/data_platform/.local
```

Lặp với 100000 và 1000000 rows. Generator có duplicate, cập nhật nội dung và skew, luôn ghi dưới `benchmark/`. Chạy `spark-submit tools/data_platform/spark_job.py --input <parquet> --output <new-silver-path> --partitions 4`, bật `spark.eventLog.enabled` và `spark.eventLog.dir` khi submit. `explain(formatted)` in physical plan; thay partitions và so shuffle/read/write trong UI.

Spark local có thể chạy History Server từ event logs. Managed Spark runtime 3.0 có Spark UI riêng; runtime này không hỗ trợ Persistent History Server của dịch vụ. Không nhầm hai cách xem UI. Nguồn: https://docs.cloud.google.com/managed-spark/docs/concepts/versions/spark-runtime-3.0.

Với event logs ở `tools/data_platform/.local/spark-lab/events`, chạy `docker compose -f tools/data_platform/spark-compose.yml --profile history up -d`, rồi mở http://localhost:18080. Chọn ứng dụng để xem SQL plan, stages, tasks và shuffle. Dừng bằng cùng lệnh compose với `stop`. Có thể đặt `HAIDO_SPARK_EVENT_DIR` để đọc bộ log khác.

Hoàn thành khi: Python/Spark khớp với partitions 1 và 3; ghi lại input size, version, thời gian, shuffle bytes và skew. Tách số đo khỏi kết luận về tăng tốc.

## Bài lab 4 — GCP và GitHub Actions

Theo [runbook.md](runbook.md): tạo tài nguyên sau dự toán, chạy Zalo shadow, pilot ba ngày, bật lịch khi chi phí đạt mục tiêu, rồi mở rộng nguồn. Theo dõi từng job trên tab Actions. Bài tập lỗi: dừng sau upload, làm dbt parity fail, ngắt publisher trước close, rồi retry.

Hoàn thành khi: xem được failed job và "Re-run failed jobs" chỉ chạy lại job đó; replay bảy ngày không tạo trùng; API đọc được snapshot hoàn chỉnh trên database candidate. Production cần ba snapshot mỗi nguồn và bảy snapshot toàn kho có bằng chứng khớp và thử rollback.

## Dictionary và lineage

| Tập dữ liệu | Grain / mục đích |
|---|---|
| Bronze postings | Một event nội dung sau redact trong một batch |
| Bronze listings | Một kết quả listing, gồm completion và URL quan sát được |
| Manifest | Commit marker, checksum, generation và row count của hai object |
| Silver facts | Toàn bộ event hợp lệ, có normalized fields; không loại mất lịch sử |
| Silver extraction / members | Bản đại diện và ánh xạ phục vụ extraction; tách khỏi clustering thống kê |
| BigQuery events | Event ID duy nhất theo logic MERGE, partition ngày, cluster nguồn/posting |
| BigQuery source_runs | Source-run event bất biến, giữ listing JSON và manifest key |
| Cell members / cluster skills | Input SQL skill mart theo snapshot và khóa ô |
| stat_skill_rates | Snapshot + role + branch + seniority + years + scope + skill |
| Publication receipt | Snapshot + checksum của kết quả đã chốt; nằm ngoài schema `haido` |

Mỗi bundle có lineage event IDs; tra event trong BigQuery raw để lấy bronze URI/generation. Với lab offline, tra event trong postings của manifest. dbt lineage mô tả từ typed inputs đến marts; source-to-bronze nằm trong manifest, không được trình bày như dbt tự phát hiện toàn bộ nguồn ngoài.
