# Research: Bronze Parquet

## Quyết định

- Ghi bằng `pyarrow.parquet.write_table` vào `filesystem.open_output_stream(path)`. Cùng một hàm chạy được với `LocalFileSystem` (test) và `S3FileSystem` (MinIO).
- Partition kiểu hive, đặt `source` và `snapshot_id` trong đường dẫn, để DuckDB và pyarrow bỏ qua được cả thư mục khi lọc.
- Watermark lấy từ footer Parquet trên lake, không có file trạng thái riêng.
- Không dùng pandas: bronze không biến đổi gì, nên không cần.

## Các repo công khai đã đọc

- [CHINGBOH/ecommerce-analytics @ eb29095, `lake/ingest_events.py`](https://github.com/CHINGBOH/ecommerce-analytics/blob/eb290957ba63fb87c30bfacde94a12509c64db6b/lake/ingest_events.py) (MIT): `write_table` nhận `filesystem` tùy chọn, ghi qua `open_output_stream`; `S3FileSystem(endpoint_override=..., scheme="http")` cho MinIO; bronze có cột `ingested_at`. **Lấy**: cách truyền filesystem vào hàm ghi, cột `ingested_at`. **Không lấy**: partition theo `run=<timestamp>` (mỗi lần chạy lại thành một bản nữa, không idempotent), pandas, đọc lại toàn bộ bảng nguồn mỗi lần.
- [robsonscheffer/brasildb @ f74da03, `brasildb/lake.py`](https://github.com/robsonscheffer/brasildb/blob/f74da035bd5ebd1873db2dd7e6de9ca85cd1f096/brasildb/lake.py) (không ghi giấy phép, chỉ đọc ý, không chép mã): dựng `S3FileSystem` từ biến môi trường, tách scheme ra khỏi URL endpoint; thư mục hive `col=value`; mở dataset bằng DuckDB. **Lấy ý**: tách scheme từ URL endpoint, hive partition. **Không lấy**: `_delete_stale` (xóa file cũ khi ghi lại), vì bronze không được xóa.
- [Apache Arrow, `pyarrow.fs.S3FileSystem`](https://arrow.apache.org/docs/python/generated/pyarrow.fs.S3FileSystem.html): khi có `endpoint_override` thì mặc định dùng path-style, hợp với MinIO.
