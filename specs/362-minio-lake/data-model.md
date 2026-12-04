# Data model: MinIO

Không đổi bảng, cột hay revision Alembic.

| Thứ mới | Ở đâu |
|---|---|
| Bucket `haido-lake` | volume Docker `lake_data`, mount vào `/data` của `lake` |
| Policy `haido-pipeline-rw` | `s3:GetObject`, `s3:PutObject` trên `haido-lake/*`; `s3:ListBucket`, `s3:GetBucketLocation` trên `haido-lake` |
| User `HAIDO_LAKE_ACCESS_KEY` | gắn policy trên; key nằm trong `.env` (cho scraper) và `lake.env` (cho `lake-init` tạo user) |
| Key root `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD` | chỉ ở `lake.env` |
