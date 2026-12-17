# HaiDoIT — Hải Đồ Thị Trường Kỹ Năng IT Việt Nam

**Live Demo:** [haidoit.io.vn](https://haidoit.io.vn)

**HaiDoIT** là nền tảng thu thập, chuẩn hóa và phân tích nhu cầu kỹ năng ngành CNTT tại Việt Nam từ 8 trang tuyển dụng lớn (*TopCV, ITviec, VietnamWorks, CareerLink, ITNavi, TopDev, Zalo Careers, MoMo Careers*). Dự án bao gồm ứng dụng web tương tác (Next.js + FastAPI), đường ống dữ liệu tự động hằng đêm (Airflow, GCS, BigQuery, dbt, PySpark) và báo cáo phân tích **Power BI**.

---

## Preview giao diện Web

Ứng dụng web tại [haidoit.io.vn](https://haidoit.io.vn) hỗ trợ lọc nhu cầu tuyển dụng theo **17 nhóm vai trò**, **cấp bậc** (*Intern/Fresher/Junior/Mid/Senior/Lead*), **số năm kinh nghiệm**, với 3 chế độ xem (**Bản đồ 3D**, **Biểu đồ 2D**, **Bảng**) cùng các màn hình *Insights*, *Cố vấn* và *Soi tin*.

![HaiDoIT Web Preview](docs/web_preview.png)

---

## Power BI Dashboard

Báo cáo Power BI ([`bi/haidoit_skill_market.pbix`](bi/haidoit_skill_market.pbix)) được xây dựng trên dữ liệu đã chuẩn hóa từ PostgreSQL của HaiDoIT (**6.755** tin IT hợp lệ, **271** kỹ năng, **8** nguồn tuyển dụng, **30** tỉnh/thành) với mô hình dữ liệu quan hệ **`1 : *`** (`fact_jobs` ↔ `bridge_job_skills`) để tránh đếm lặp kỹ năng và hỗ trợ lọc chéo 2 chiều.

![HaiDoIT Power BI Dashboard](bi/dashboard_preview.png)

Xem chi tiết Data Model, các bước làm sạch Power Query và hướng dẫn mở file tại [`bi/README.md`](bi/README.md).

---

## Kiến trúc hệ thống

| Tầng | Công nghệ | Vai trò |
| :--- | :--- | :--- |
| **Web & API** | Next.js, TypeScript, FastAPI, PostgreSQL | Hiển thị bản đồ 3D, biểu đồ nhu cầu kỹ năng, lọc vai trò/cấp bậc/tỉnh thành |
| **Thu thập & Điều phối** | Python, Apache Airflow 3.4 (Docker Compose) | Crawl hằng đêm 8 nguồn lúc 02:00, redact PII, ingest và backup tự động |
| **Data Lake & Warehouse** | Google Cloud Storage (Parquet), BigQuery, dbt | Lưu snapshot lịch sử, xây dựng các bảng `haido_marts` và 24 bài test chất lượng dữ liệu |
| **Khử trùng lặp & IaC** | PySpark (Dataproc Serverless), Terraform | Gom cụm tin tuyển dụng trùng chéo giữa các nền tảng; quản lý hạ tầng GCP bằng code |
| **BI & Reporting** | Power BI Desktop (PBIR, Power Query, DAX) | Báo cáo tương tác theo Role, Seniority, Province, Source và Top Skills |

Chi tiết vận hành Data Platform xem thêm tại [`docs/data-platform/README.md`](docs/data-platform/README.md).

---

## Cài đặt ban đầu (Setup)

Cài đặt phụ thuộc cho Python và Web:

```bash
# Cài đặt phụ thuộc Python (bao gồm dev tools: pytest, ruff, alembic)
uv sync

# Cài đặt phụ thuộc Web (Next.js, React, Tailwind)
npm --prefix web ci
```

---

## Khởi chạy môi trường phát triển (Local Dev)

### 1. Chạy dịch vụ cục bộ qua Docker Compose
Khởi động cụm Postgres 18.6, API FastAPI và Web Next.js:

```bash
docker compose -f deploy/compose.local.yml up -d --wait
```

Dịch vụ sẵn sàng tại:
- **Web:** http://localhost:3000
- **API (OpenAPI docs):** http://localhost:8000/docs
- **Postgres:** `127.0.0.1:5433` (user: `haido`, password: `haido_local`, db: `haido`)

Dừng dịch vụ:
```bash
docker compose -f deploy/compose.local.yml down
```

### 2. Di trú cơ sở dữ liệu (Alembic)
Di trú chạy trên Postgres local (cổng `5433`):

**Trên PowerShell (Windows):**
```powershell
$env:HAIDO_DATABASE_URL="postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido"
uv run alembic upgrade head
# Quay về base:
uv run alembic downgrade base
```

**Trên Bash (Linux/macOS):**
```bash
HAIDO_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido uv run alembic upgrade head
HAIDO_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido uv run alembic downgrade base
```

### 3. Chạy từng tầng độc lập cho phát triển hằng ngày

- **API:**
  > **Lưu ý:** Nếu container `api` trong Docker Compose đang chạy, nó sẽ chiếm cổng `8000`. Dừng container API trước khi chạy uvicorn tại chỗ: `docker compose -f deploy/compose.local.yml stop api`.
  ```bash
  uv run uvicorn haido_api.main:app --host 127.0.0.1 --port 8000 --reload
  ```

- **Web (Next.js):**
  > **Lưu ý:** Web đọc `API_BASE_URL` lúc chạy để proxy sang backend (mặc định `http://localhost:8000`).
  ```bash
  npm --prefix web run dev
  ```

### 4. Chốt snapshot và vòng đời tin (CLI)

Hai bước chạy tay nằm ở `haido_core/steps/`:

| Lệnh | Việc làm |
| :--- | :--- |
| `uv run python -m haido_core.cli ingest --snapshot S` | Mở snapshot `S` (`open`), chép lượt chạy, quan sát và dữ kiện tin từ bảng scraper. Chạy lại cho `S` đang `open` không sinh hàng trùng. |
| `uv run python -m haido_core.cli lifecycle --snapshot S` | Tính số lần thấy, ngày thấy đầu/cuối, số lần đăng lại, `absent`, `in_window` và ghi `stat_job_lifecycle` kèm `config_version`. |

`S` có dạng `YYYY-MM-DD` theo múi giờ `Asia/Ho_Chi_Minh` (bỏ trống sẽ lấy hôm nay). `window_days` và danh sách nguồn đọc tự động từ `config/rules.toml`.

Biến môi trường chính:
- `HAIDO_SCRAPER_DATABASE_URL`: Kết nối chỉ-đọc tới bảng scraper (`jobs`, `job_observations`, `source_runs`).
- `HAIDO_DATABASE_URL`: Đích lưu schema `haido` (`postgresql+psycopg://...`).
- `HAIDO_ALLOW_REMOTE_WRITE=1`: Bắt buộc đặt cờ nếu đích không phải `localhost` / `127.0.0.1` / `postgres`.

> **Lưu ý trên Windows:** Dùng `127.0.0.1` thay cho `localhost` khi kết nối Postgres cổng `5433` để tránh độ trễ phân giải IPv6.

---

## Kiểm thử và cổng chất lượng

- **Tạo DB test một lần trên Postgres local:**
  ```bash
  docker compose -f deploy/compose.local.yml exec -T postgres psql -U haido -d haido -c "CREATE DATABASE haido_test"
  ```
- **Chạy kiểm thử Python (pytest):**
  ```bash
  # Chạy test không cần Postgres:
  uv run pytest -q

  # Chạy kèm test có marker postgres (tên DB phải kết thúc bằng _test):
  HAIDO_TEST_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido_test uv run pytest -q
  ```
- **Lint Python & Cổng kiến trúc (AD-24):**
  ```bash
  uv run ruff check .
  python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7
  ```
- **Lint, Build & Test Web (Vitest + Testing Library, yêu cầu Node `^22.22.2` hoặc `>=24.15.0`):**
  ```bash
  npm --prefix web run lint
  npm --prefix web run build
  npm --prefix web run test
  ```
