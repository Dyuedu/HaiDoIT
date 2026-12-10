# deploy/

File cấu hình chính của production là **`compose.prod.yml`** (API, web) và **`compose.scraper.yml`** (lượt đêm). Biến môi trường của cả hai nằm ở `.env` trên VPS, mẫu là `.env.example`. Airflow ở `tools/data_platform/airflow/` (#391).

## Chạy trên VPS (`/opt/haidoit/deploy`)

| File | Vai trò | Ai dùng |
|---|---|---|
| `compose.prod.yml` | API và web của production | `vps-deploy.sh` |
| `compose.scraper.yml` | Scraper, kho, chạy theo lượt đêm | `daily.sh` |
| `compose.proxy.yml` | Nginx Proxy Manager (TLS, domain) | cài tay một lần |
| `.env.example` | Mẫu `.env` cho hai compose trên | người vận hành |
| `daily.sh` | Lượt đêm: crawl, redact, ingest, kho, backup | cron 02:00 |
| `crontab.txt` | Crontab của user deploy (daily.sh, tắt/bật Airflow) | `crontab crontab.txt` |
| `backup.py`, `backup.env.example` | Backup DB ra ngoài VPS (#107) | `daily.sh` |
| `vps-deploy.sh` | Kéo image, up, dọn tag cũ | workflow Deploy đẩy qua ssh, không nằm trên VPS |

Workflow Deploy chép các file trên (trừ `compose.proxy.yml`, `crontab.txt`) lên VPS mỗi lần deploy.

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
