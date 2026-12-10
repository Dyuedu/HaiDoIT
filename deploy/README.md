# deploy/

File cấu hình chính của production là **`compose.prod.yml`** (API, web) và **`compose.scraper.yml`** (lượt đêm). Biến môi trường của cả hai nằm ở `.env` trên VPS, mẫu là `.env.example`. Airflow ở `tools/data_platform/airflow/` (#391).

## Chạy trên VPS (`/opt/haidoit/deploy`)

| File | Vai trò | Ai dùng |
|---|---|---|
| `compose.prod.yml` | API và web của production | `vps-deploy.sh` |
| `compose.scraper.yml` | Scraper, kho, chạy theo lượt đêm | `daily.sh` |
| `compose.proxy.yml` | Nginx Proxy Manager (TLS, domain) | cài tay một lần |
| `.env.example` | Mẫu `.env` cho hai compose trên | người vận hành |
| `daily.sh` | Lượt đêm: crawl, redact, ingest, kho, backup. `daily.sh step <bước>` chạy một bước (#400) | DAG `haido_crawl` của Airflow gọi từng bước; cron dự phòng gọi cả lượt |
| `crontab.txt` | Crontab mặc định: lượt đêm chạy bằng DAG `haido_crawl`, cron chỉ chắc Airflow đang bật | `crontab crontab.txt` + unpause `haido_crawl` |
| `crontab.daily-sh.txt` | Crontab dự phòng: daily.sh 02:00, tắt Airflow 01:50, bật lại sau | `crontab crontab.daily-sh.txt` + pause `haido_crawl` |
| `backup.py`, `backup.env.example` | Backup DB ra ngoài VPS (#107) | `daily.sh` |
| `vps-deploy.sh` | Kéo image, up, dọn tag cũ | workflow Deploy đẩy qua ssh, không nằm trên VPS |

Workflow Deploy chép các file trên (trừ `compose.proxy.yml`) lên VPS mỗi lần deploy. Chép crontab không tự cài: đổi chế độ bằng lệnh `crontab` ở cột cuối.

## Build image (GitHub Actions)

| File | Image |
|---|---|
| `api.Dockerfile` | `haidoit-api` |
| `web.Dockerfile` | `haidoit-web` |
| `warehouse.Dockerfile` + `warehouse-night.sh` | `haidoit-warehouse` (kho chạy trong lượt đêm) |

## Chỉ dùng trên máy dev

| File | Việc |
|---|---|
| `compose.local.yml` | Chạy cả hệ thống ở máy, CI smoke test |
| `compose.demo.yml` | Phủ lên `compose.local.yml` để demo bằng snapshot thật |
| `compose.loadtest.yml` | Đo tải (#342), xem `tools/loadtest/README.md` |
| `topcv-manual.sh` | Crawl TopCV tay trên máy người thật khi lượt tự động hỏng (#302) |
