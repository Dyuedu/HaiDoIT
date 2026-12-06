# Backup kho ngoài VPS

Input: https://github.com/Dyuedu/HaiDoIT/issues/107

Status: In progress

Given lịch đêm và cấu hình S3 riêng, When pg_dump thành công, Then kiểm được đối tượng S3 và giữ 14 bản thành công.

Given dump đã ghi, When thử phục hồi, Then tải về, đối chiếu checksum và phục hồi vào PostgreSQL cô lập.
