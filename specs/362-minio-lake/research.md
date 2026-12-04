# Research: MinIO chạy riêng trên VPS

## Quyết định

- Image: `pgsty/silo`, ghim tag và digest. Image chính thức của MinIO không kéo được nữa (kiểm ngày 04/12/2026: Docker Hub báo repo không tồn tại, quay.io trả 401). Silo là fork còn được bảo trì: commit mới nhất ngày 04/12/2026, release 2026-11-12, AGPL-3.0, giữ biến `MINIO_*` và định dạng dữ liệu.
- Không mở cổng, tắt console. Pipeline dùng key riêng; policy viết tay, không dùng policy có sẵn `readwrite` vì nó cho xóa và cho mọi bucket.
- Healthcheck bằng `curl` tới `/minio/health/live`; `lake-init` chờ `service_healthy`, nên không cần vòng lặp chờ.

## Các repo công khai đã đọc

- [splitgraph/seafowl @ c126a02, `docker-compose.yml`](https://github.com/splitgraph/seafowl/blob/c126a02e419046ce377f80a87ecef30cc8bc7d44/docker-compose.yml) (Apache-2.0): service `createbuckets` dùng image `mc`, chờ `condition: service_healthy`, tạo bucket, user, gắn policy. **Lấy**: cách tách service init chạy một lần, có healthcheck và `depends_on`. **Không lấy**: `minio:latest`, mở cổng 9000/9001, `mc rm -r --force` bucket (xóa dữ liệu mỗi lần chạy), `anonymous set public`, policy `readwrite`.
- [pgsty/silo @ README](https://github.com/pgsty/silo) (AGPL-3.0): image có sẵn client `mcli`, entrypoint đổi `server` thành `silo server`. **Lấy**: dùng `mcli` trong cùng image cho `lake-init`, không kéo thêm image `mc`.
- [CHINGBOH/ecommerce-analytics @ eb29095, `lake/ingest_events.py`](https://github.com/CHINGBOH/ecommerce-analytics/blob/eb290957ba63fb87c30bfacde94a12509c64db6b/lake/ingest_events.py) (MIT): lake chạy theo một compose profile riêng. **Không lấy** profile: lake ở Hải Đồ chạy thường trú cùng lượt đêm.

## Nguồn về tình trạng MinIO

- [MinIO Is Dead, Long Live MinIO](https://blog.vonng.com/en/db/minio-resurrect/); [MinIO is archived: self-hosted S3-compatible storage compared](https://wz-it.com/en/blog/minio-successor-s3-storage-comparison/).
