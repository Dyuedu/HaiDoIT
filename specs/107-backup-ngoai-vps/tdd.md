# Red–Green

## RED 2026-12-06

pytest tests/deploy/test_fr45_s3_backup.py: lỗi thu thập vì chưa có module backup.

## GREEN cục bộ 2026-12-07

Hai test retention và giữ bản cũ khi upload lỗi đã qua. Cần xác minh bucket S3 thật và phục hồi ngoài VPS.

## Phục hồi PostgreSQL cục bộ 2026-12-07

pg_dump định dạng custom và pg_restore với schema haido trên database riêng hoàn tất. Bản phục hồi có 3 phiên, bằng số bản ghi của DB nguồn tại thời điểm dump. Còn cần xác minh thiết lập ngoài VPS trên bucket S3 thật.
