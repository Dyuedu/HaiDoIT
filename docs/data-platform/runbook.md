# Vận hành và chuyển giao

## Chuẩn bị

1. Cấu hình GCP project có billing; ADC hoặc service account chỉ đặt trên máy, không gửi vào chat/commit.
2. `terraform -chdir=tools/data_platform/terraform init`, rồi `plan` với file tfvars riêng. Kiểm tra dự toán trước `apply`. Region cố định Singapore; bucket prefix phải duy nhất. Billing account để trống sẽ không tạo budget alert.
3. Lưu Terraform state ở backend GCS riêng có versioning trước khi có nhiều người vận hành; file state local không commit.
4. Chép các output Terraform vào `platform.env`, credential mount `/run/secrets/gcp.json`. CI WIF chỉ cho nhánh main của repo; workflow kiểm thử hiện tại không dùng credential cloud.
5. Đo `free -m`, `docker stats --no-stream`, `sar -r` quanh giờ crawl và dung lượng đĩa trên VPS. Đo 2026-12-08: 2 CPU/3,8 GB, còn khoảng 950 MB lúc crawl, nên điều phối ở GitHub Actions.

Terraform tạo bucket bronze không có delete/overwrite cho uploader/pipeline, bucket artifact, dataset raw, network/subnet private Google access, service accounts, WIF và budget alert tùy chọn. Không tạo VM hoặc managed Airflow (Cloud Composer vượt ngân sách). Spark serverless phát sinh compute khi submit; không có cluster chờ thường trực.

## Cài phần VPS và GitHub Actions mà chưa chuyển production

VPS hiện có 2 vCPU / 3,8 GB và lúc crawl chỉ còn khoảng 950 MB trống, nên không cài scheduler thường trú.

**VPS (capture + export):**
- Tạo `/opt/haidoit/de/` gồm `platform.env` (từ `tools/data_platform/platform.env.example`), `capture.sh` (chép từ `tools/data_platform/vps/capture.sh`) và thư mục capture root.
- Tạo key cho service account `haido-uploader` (chỉ tạo/đọc bronze, không xóa), lưu chmod 600 và trỏ `HAIDO_UPLOADER_KEY_FILE` tới đó. Không đặt key của `haido-pipeline` trên VPS.
- Image worker và scraper pin theo commit SHA. Đặt `HAIDO_CLOUD_EXECUTION_ENABLED=1` để `export` được ghi GCS.
- Thêm cron sau `daily.sh`: `15 4 * * * /opt/haidoit/de/capture.sh >> /opt/haidoit/logs/de-capture.log 2>&1`. Script dùng chung `daily.lock` qua worker nên không chạy chồng với crawl cũ; container worker bị giới hạn 1 GB RAM.
- Dọn đĩa trước khi kéo image mới (còn khoảng 9 GB): `docker builder prune` sau khi xác nhận.

**GitHub (phần cloud):**
- Repository variables: `GOOGLE_CLOUD_PROJECT`, `HAIDO_WIF_PROVIDER` (output `github_identity_provider`), `HAIDO_PIPELINE_SERVICE_ACCOUNT`, `HAIDO_BRONZE_BUCKET`, `HAIDO_ARTIFACT_BUCKET`, `HAIDO_RAW_DATASET`, `HAIDO_SPARK_SERVICE_ACCOUNT`, `HAIDO_SPARK_SUBNETWORK`, `HAIDO_BASELINE_KEY`, `HAIDO_CLOUD_EXECUTION_ENABLED`, `HAIDO_PUBLISH_ENABLED`, `HAIDO_SCHEDULE_ENABLED`.
- Environment `data-platform-publish` giữ secret `HAIDO_SERVING_DATABASE_URL`; có thể bật required reviewer để duyệt từng lần publish.
- Giữ `HAIDO_PUBLISH_ENABLED=0`, `HAIDO_SCHEDULE_ENABLED=0` cho tới khi có evidence. Evidence đặt ở `gs://<artifact-bucket>/evidence/cost-pilot.json` và `warehouse.json`.
- WIF chỉ nhận token của nhánh `main`, nên workflow chỉ chạy được cloud từ main.

## Pilot Zalo và chi phí

1. Điền cấu hình thật, kiểm tra IAM và có ước tính trước lần submit đầu. Đặt cloud execution = 1, publisher vẫn = 0.
2. Chạy `capture.sh` trên VPS với Zalo, rồi chạy workflow "Data platform pipeline" bằng tay (để trống start/end). Các job ghi batch, raw BigQuery, silver, run-isolated inputs/marts và validated artifact; API chưa đổi.
3. Lặp ba ngày, lấy chi phí billing thực tế cho Spark, BigQuery, storage và network. Tính `cost_report` từ daily totals, cộng cả khoản tháng cố định. Dự toán dùng 31 ngày; chỉ đạt khi <= $50/tháng.
4. Lưu `cost-pilot.json` có `pilot_days` và `projected_monthly_usd` lên `gs://<artifact-bucket>/evidence/`. Chỉ đặt `HAIDO_SCHEDULE_ENABLED=1` sau pilot; job `plan` kiểm tra file này cho mỗi lần chạy theo lịch.
5. Budget alert 50/80/100% là cảnh báo, không phải hard cap. Query có bytes limit, Spark có TTL 30 phút, tắt dynamic allocation, hai executors; Spark chỉ chạy khi dispatch với `spark: true`. Nếu vượt mục tiêu, giữ chạy thủ công và pipeline cũ.

Ví dụ tính bằng Python (chi phí phải lấy từ billing của bạn):

```python
import json
from tools.data_platform.costs import cost_report
report = cost_report(json.load(open('measured-costs.json')))
print(json.dumps(report))
```

`measured-costs.json` có `fixed_monthly_usd` và `days`, mỗi ngày gồm `date`, `spark`, `bigquery`, `storage`, `network`. Không mặc định thành phần chưa đo bằng 0. Billing có độ trễ, nên đây là gate vận hành, không bảo đảm tuyệt đối hóa đơn.

## Mở rộng nguồn và tiếp quản

Thứ tự: Zalo → ITNavi → CareerLink → VietnamWorks → TopDev → MoMo → ITviec → TopCV. Với nguồn cần browser/session hoặc bị chặn, giữ cách thu thập thủ công hiện tại cho tới khi kiểm chứng nguồn đó trên VPS; không đánh dấu toàn nguồn hoàn thành bằng fixture.

- Chạy shadow song song, dùng listing và facts đóng băng giống nhau khi so số liệu; crawl hai thời điểm khác nhau không phải phép thử parity hợp lệ.
- Trước khi bỏ phần crawl cũ của một nguồn, cần ba ngày liên tiếp đạt kiểm tra. Cấu hình `HAIDO_ENABLED_SOURCES` trong `platform.env` là danh sách nguồn pipeline mới sở hữu.
- Khi thay entry cron để nhường nguồn, giữ nguyên các nguồn chưa chuyển và beat-two LLM. Code này **không tự sửa cron hoặc xóa daily.sh**. LLM/extraction cũ tiếp tục độc lập; pipeline thống kê mới dùng deterministic FactLabeler.
- Bootstrap bằng `python -m tools.data_platform.cli import-legacy --cutoff YYYY-MM-DD --bucket <bronze-bucket>`; URL lấy từ `HAIDO_LEGACY_DATABASE_URL`. Export dùng transaction REPEATABLE READ + READ ONLY và chỉ nhận cutoff đã chốt. Điền `HAIDO_BASELINE_KEY` từ kết quả; dữ kiện cũ giữ nhãn/skills đã lưu, không tạo JD giả. Baseline khác phiên bản classifier/vocabulary trong cửa sổ phải có redacted evidence trước khi refresh; thiếu evidence thì chặn chuyển giao. Bronzes S3 cũ cần import tường minh, không được coi là GCS manifest v1.
- Warehouse cutover cần đủ tám nguồn và bảy snapshot toàn kho khớp, API contract xanh, rollback đã thử. Cấu trúc evidence nằm trong `control.py` và test; `check-cutover` chỉ kiểm tra evidence, không đổi ownership.
- Khởi tạo receipt schema bằng `python -m tools.data_platform.cli init-serving` trên database candidate trước; schema production chỉ tạo ở bước triển khai đã duyệt. Không chạy Alembic destructive trên production để tạo candidate.
- Bật publisher tại ranh giới snapshot mới chưa có legacy writes. Publisher khóa snapshot, chặn ghi lẫn legacy, remap posting/run IDs, ghi facts/observations/stats và close trong cùng transaction. Snapshot cũ không bị sửa.

## Replay và phục hồi

- Chạy workflow bằng tay với `start/end`, tối đa 31 ngày mỗi lần, các ngày chạy tuần tự; workflow không có bước crawl. Một ngày không có bronze bị từ chối. Chạy bản code/config cần tái hiện.
- Upload bị ngắt: object chưa có manifest không được đọc; retry cùng frozen spool. Không đổi batch ID để che lỗi nội dung khác.
- BigQuery response bị mất: tìm job ID cũ; failed job có thể retry với attempt mới, MERGE vẫn dùng event ID.
- Spark failed: output theo attempt riêng, không overwrite output dở; giữ log và Spark UI để điều tra. Retry không sửa bronze.
- dbt fail: không tạo validated artifact và không publish. Không chạy publisher thủ công với cờ bỏ qua parity.
- PostgreSQL mất kết nối trước close: transaction rollback. Nếu response bị mất sau commit, checksum receipt khiến retry thành no-op.
- Rollback vận hành: đặt `HAIDO_SCHEDULE_ENABLED=0` và tắt cron capture, tắt publisher, trả lịch của snapshot mới về pipeline cũ; giữ nguyên snapshot đã chốt và bronze. Thử trên candidate trước production.

## Bảo trì

Lịch sử chạy nằm ở tab Actions (giữ theo retention của repo); log capture ở `/opt/haidoit/logs/de-capture.log`. Xoay key uploader định kỳ. Theo dõi source completion, manifest row count, raw/silver count, dbt result, snapshot lag, job cost và API latency. Xóa dataset input/mart đã rỗng và artifact hết hạn theo lịch vận hành; không xóa bronze thật trong đợt chuyển đổi. Các bảng run-isolated hết hạn sau bảy ngày; validated bundle vẫn giữ kết quả và lineage.
