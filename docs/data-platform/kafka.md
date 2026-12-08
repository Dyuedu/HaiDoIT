# ADR: Chuẩn bị Kafka và streaming

**Status:** Accepted for design only — #382, 2026-12-08. Chưa có broker, producer hoặc consumer chạy thật trong đợt này.

## Quyết định

Tái sử dụng event envelope của batch. Streaming là nhánh ingestion mới; dbt và serving vẫn chốt theo snapshot. Bộ điều phối batch (cron + GitHub Actions) không chạy một consumer vô hạn.

| Topic | Key | Nội dung |
|---|---|---|
| `haido.postings.v1` | posting_id | Event nội dung đã redact |
| `haido.source-runs.v1` | source + snapshot_id | Listing progress/completion, URL observations |
| `haido.dlq.v1` | event_id khi có | Envelope sai schema, lý do, payload sau redact |

Envelope v1: `schema_version`, `event_id`, `posting_id`, `content_hash`, `source`, `snapshot_id`, `batch_id`, `observed_at`, `payload`; bổ sung `event_time`, `produced_at`, `sequence`, `is_synthetic`. Replay phải giữ nguyên event ID; cập nhật nội dung tạo event mới. Không dùng Kafka offset làm posting identity.

## Luồng và tính đúng

Producer giả lập → Kafka → Spark Structured Streaming → GCS bronze/silver → BigQuery → dbt → publish snapshot.

- Thiết kế at-least-once; sink merge chống trùng bằng event_id và commit microbatch có manifest. Không tuyên bố exactly-once toàn hệ thống chỉ vì có checkpoint.
- Checkpoint bền vững riêng cho query/version, không dùng chung checkpoint giữa hai consumer khác logic. Giữ topic/partition/offset trong provenance.
- Watermark bài lab: 24 giờ event-time. Quá watermark vẫn lưu bronze, đưa vào reconciliation; không âm thầm bỏ dữ liệu.
- Source completion là event riêng. Stream tạm im lặng không chứng minh listing đã quét đủ hoặc tin đã bị gỡ.
- Snapshot đã chốt bất biến. Late events không sửa serving; tạo candidate/reconciliation report và chỉ publish theo quy tắc revision riêng khi được thiết kế sau này.
- Dedupe trạng thái phải có retention; giữ lookup event IDs ở sink để replay sau khi state watermark hết hạn vẫn không nhân đôi dữ liệu.

## Bài thực hành tương lai

Broker Kafka KRaft trong môi trường lab riêng, ba partitions cho postings. Producer có seed, target events/second, duration, duplicate ratio, update ratio, skew và late-data ratio. Dùng hostname `.example`, cờ synthetic và topic/bucket/dataset riêng; không đánh benchmark vào nguồn tuyển dụng.

Nghiệm thu tương lai: tăng tải theo bậc và đo lag/throughput/p95 latency; kill consumer giữa commit rồi khởi động lại; replay offsets; inject duplicate và out-of-order; đưa late event >24 giờ; schema sai đi DLQ; kết quả cuối khớp batch trên cùng event set. Kafka retention ban đầu bảy ngày; GCS giữ lịch sử dài hơn để replay khi offset đã hết hạn.
