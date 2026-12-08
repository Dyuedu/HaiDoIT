# Feature Specification: Pipeline học tập GCS / BigQuery

**Feature Branch**: `feat/382-cloud-data-platform`
**Created**: 2026-12-08
**Status**: Code implemented and locally verified; 2026-12-08 đổi điều phối từ Airflow sang cron VPS + GitHub Actions (VPS 2 vCPU/3,8 GB, người dùng chọn hướng 1). Cloud pilot và production acceptance còn mở, xem `docs/data-platform/verification.md`.
**Input**: https://github.com/Dyuedu/HaiDoIT/issues/382 và kế hoạch người dùng duyệt trong phiên này.

## User Scenarios & Testing

### US1 — Truy vết và replay (P1)
Given một batch đã redact, When commit rồi replay ba lần, Then chỉ có một event logic và truy được bronze.
Given upload bị ngắt, When chạy lại, Then chỉ manifest hoàn chỉnh được load.
Given cùng batch ID nhưng nội dung khác, When commit, Then từ chối ghi đè.

### US2 — Mart và tương đương xử lý (P1)
Given cùng tập tin đã phân loại và cấu hình đóng băng, When Python, Spark và dbt xử lý, Then số đếm khớp và tỷ lệ sai số <= 1e-9.
Given kỹ năng NULL/rỗng hoặc cụm trùng nguồn, When tổng hợp, Then giữ mẫu số và membership theo domain hiện tại.

### US3 — Điều phối và chuyển giao (P2)
Given lỗi một job (load một manifest, build hoặc publish), When retry tự động hoặc "Re-run failed jobs" trên GitHub Actions, Then chỉ job lỗi chạy lại với attempt mới, các job đã xong giữ nguyên.
Given replay ngày cũ qua workflow_dispatch (tối đa 31 ngày), When chạy, Then chỉ dựng lại từ bronze đã commit, không crawl và không publish dữ liệu dở.
Given crawler ghi nối thêm vào raw JSONL, When capture hai batch liên tiếp, Then batch sau chỉ chứa dòng của chính nó.
Given snapshot đã chốt, When publish lại, Then cùng checksum là no-op, khác checksum bị từ chối.
Given chưa đủ bằng chứng parity và chi phí, When yêu cầu cutover, Then từ chối.

## Requirements
- FR1: Chỉ dữ liệu đã redact rời máy thu thập; giữ listing completion và quan sát từng ngày.
- FR2: Batch manifest bất biến, checksum, generation và schema version; event IDs ổn định qua retry.
- FR3: CLI export/load/replay, Python reference, PySpark tương đương, dbt BigQuery mart.
- FR4: IaC GCP region asia-southeast1; VPS chỉ crawl/redact/export bằng cron, không có scheduler thường trú; GitHub Actions (WIF, không key dài hạn) điều phối load/build/publish/replay; Spark Dataproc chỉ chạy khi bật tay; budget mục tiêu $50/tháng.
- FR5: Giữ API/Postgres, chuyển giao từng nguồn và toàn bộ warehouse sau cổng nghiệm thu.
- FR6: Kafka chỉ thiết kế; dữ liệu giả lập tách khỏi dữ liệu thật.

## Success Criteria
Kiểm thử local/CI xanh; pilot cloud ba ngày <= ngân sách; ba snapshot mỗi nguồn và bảy snapshot toàn warehouse đạt parity; thử rollback. Không coi test giả lập là bằng chứng cloud production.
