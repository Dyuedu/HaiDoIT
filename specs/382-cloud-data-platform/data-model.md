# Data Model #382

Không sửa bảng hoặc revision Alembic production ở đường xử lý opt-in.

Bronze: source/snapshot_id/batch_id; postings.parquet, listings.parquet, manifest.json. event_id hash batch/type/posting/content; posting_id hash source/URL. Payload sau redact; observed_at UTC; ngày Việt Nam tường minh.

BigQuery: raw events và source runs; silver typed facts/observations; marts dùng grain tương thích stat_skill_rates. Provenance: event_id, bronze_uri/generation, code/config/vocab versions.

PostgreSQL: publisher dùng các bảng và khóa `haido` hiện có, transaction, advisory lock, remap IDs; snapshot chốt bất biến. Lệnh opt-in `init-serving` tạo `data_platform.publications(snapshot_id date PK, checksum text, published_at timestamptz)` làm receipt trong cùng transaction với publish. Chỉ tạo trong DB test ở phiên này, chưa tạo production. Cutover evidence là file mount chỉ đọc.

Baseline legacy là JSON export READ ONLY của các bảng observations, facts, postings và runs tới cutoff đã chốt; không lấy JD hiện tại để giả làm JD lịch sử. Bundle lưu cấu hình và code/config digests để truy vết lần tính.

2026-12-08 (đổi điều phối): không đổi bảng, cột hay revision Alembic. Bronze giữ nguyên layout; chỉ thư mục tạm của crawler trên VPS đổi thành `<capture_root>/sources/<source>/<batch_id>/`. Evidence chi phí/cutover có thể đặt ở `gs://<artifact-bucket>/evidence/`.
