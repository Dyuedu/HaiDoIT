# Feature Specification: Lượt đêm chạy bằng DAG haido_crawl thay cho cron daily.sh

**Feature Branch**: `gh-400-crawl-tren-airflow`

**Created**: 2026-12-10

**Status**: Đã merge (PR #401) và chuyển sang chạy thật ngày 10/12/2026: `deploy/crontab.txt` đã cài, `haido_crawl` đã unpause, lượt đầu 02:00 ngày 11/12. AC3 (đo RAM 3 đêm) còn mở tới 13/12. Crontab cũ lưu ở `/opt/haidoit/logs/crontab-before-400.txt`.

**Input**: Issue #400 (https://github.com/Dyuedu/HaiDoIT/issues/400). Phục vụ #326. Thay đổi AC2 của #391 (Airflow tắt trong giờ crawl): từ #400 việc đó chỉ còn ở cron dự phòng.

## Bối cảnh

Đêm 10/12 ITviec hỏng mà log vẫn in OK, phải ssh vào chạy lại tay (#398). Trên Airflow, mỗi nguồn là một task có trạng thái, tự thử lại, và chạy lại được một nguồn bằng nút Clear. VPS 3,8 GB: Airflow rảnh khoảng 515 MB (đo 10/12: scheduler 260, api 124, dag-processor 113, db 20); Chrome của crawler giới hạn 1,5 GB. Airflow 3 cần api-server để task chạy (lỗi "Could not reach the Execution API server" của #391), nên không tắt được api-server trong lúc crawl.

## Kịch bản (mỗi AC của #400 một kịch bản)

### AC1 — Mỗi nguồn, redact+ingest, kho là một task riêng, chạy lần lượt

1. **Given** DAG `haido_crawl` (02:00 Asia/Ho_Chi_Minh), **When** chạy, **Then** có task `guard`, `crawl_<nguồn>` cho 8 nguồn theo thứ tự của daily.sh, `redact_ingest`, `warehouse`, `beat_two`, `backup`, `done`; `parallelism=1` và `priority_weight` giảm dần nên chạy lần lượt.
2. **Given** một task, **When** chạy, **Then** nó gọi `bash /opt/haidoit/deploy/daily.sh step <bước>` trong scheduler, và bước đó chạy `docker compose -f compose.scraper.yml run` qua socket docker của host, cùng image, `.env`, volume và giới hạn RAM như cron.

### AC2 — Nguồn hỏng thì task đỏ và tự thử lại; các bước sau vẫn chạy

1. **Given** một nguồn hỏng, **When** `pipeline.py crawl --strict --sources <nguồn>` kết thúc, **Then** thoát 1, task đỏ, thử lại 1 lần sau 5 phút.
2. **Given** vài nguồn vẫn hỏng sau khi thử lại, **When** mọi task crawl đã xong, **Then** `redact_ingest` vẫn chạy (`none_skipped`); `warehouse` chỉ chạy khi ingest xanh; `beat_two`, `backup`, `done` vẫn chạy như daily.sh.

### AC3 — Chỉ scheduler, api-server và db của Airflow chạy cạnh crawl; đo RAM 3 đêm

1. **Given** mỗi bước crawl, **When** chạy, **Then** log in `RAM: MemAvailable thap nhat <MB>` (lấy mẫu 5 giây/lần); lượt daily.sh dự phòng cũng in cho bước trình duyệt để so sánh.
2. Điều chỉnh so với thân issue: Airflow 3 cần api-server cho task, nên api-server phải chạy; dag-processor (~113 MB) vẫn chạy để giữ cấu hình đơn giản. Quyết định giữ hay tắt bớt sau 3 đêm đo.

### AC4 — daily.sh giữ làm dự phòng, chuyển bằng cron

1. **Given** `deploy/crontab.daily-sh.txt`, **When** cài và pause `haido_crawl`, **Then** lịch cũ chạy lại nguyên vẹn (01:50 tắt Airflow, 02:00 daily.sh, 02:05 bật lại).
2. **Given** Airflow bật lại sau daily.sh và chạy lượt 02:00 bị lỡ, **When** `guard` thấy dòng cuối log ngày có `xong` hoặc `daily.lock` đang bị giữ, **Then** thoát 99, Airflow bỏ qua cả lượt (không crawl lần hai).
3. **Given** `deploy/crontab.txt` mặc định, **When** cài, **Then** không còn dòng daily.sh, không tắt Airflow; 01:45 `docker compose up -d` để chắc Airflow đang chạy.

### AC5 — haido_daily chạy sau haido_crawl

1. **Given** `done` ghi `=== <giờ> xong` vào `/opt/haidoit/logs/daily-<ngày>.log`, **When** sensor `wait_daily` của `haido_daily` đọc, **Then** bronze lên GCS như trước; không còn chờ `daily.lock` hay cron 02:05. `haido_daily` không đổi nên dùng được cho cả hai chế độ.

## An toàn và vận hành

- Socket docker là quyền ngang root trên host. Chỉ scheduler được mount; UI chỉ mở 127.0.0.1 (vào qua SSH tunnel).
- Mỗi bước giữ `daily.lock` trong lúc chạy: daily.sh không chen vào; `vps-deploy.sh` thấy khoá bận thì không `up -d` (không tạo lại scheduler giữa task), image mới dùng từ lần `up -d` sau (cron 01:45 hoặc deploy kế).
- Thử đường ống ban ngày: trigger `{"snapshot": "2099-01-01", "dry_run": true}` — mỗi bước chỉ chạy `true` trong image; xoá `/opt/haidoit/logs/daily-2099-01-01.log` sau đó.

## Ngoài phạm vi

- Tắt dag-processor trong lúc crawl (quyết sau khi đo).
- Backup trong Airflow: `backup.py` cần `aws`, `pg_dump` trên host; hiện VPS chưa có `backup.env` nên bước này bỏ qua. Khi bật backup phải chạy lại trên host hoặc thêm công cụ vào image.
