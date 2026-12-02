# Research: Xác định IP người gửi sau proxy và trần lượt

### 1. encode/uvicorn — `ProxyHeadersMiddleware`

- **Link**: https://github.com/encode/uvicorn/blob/8d8da9209ca875d44f78d49a5c1ff080498f969b/uvicorn/middleware/proxy_headers.py
- **Cách làm**: Chỉ đọc `X-Forwarded-For` khi `scope["client"]` thuộc `trusted_hosts` (IP hoặc mạng); khi đó lấy địa chỉ client tin được từ chuỗi header (`get_trusted_client_address`).
- **Lấy gì**: Quy tắc "chỉ tin header từ proxy tin cậy", danh sách IP/CIDR; đi từ phải sang trái để phần client tự ghi bên trái không đổi được khóa.
- **Không lấy**: Bật middleware cho cả app (đổi `request.client` của mọi route, đụng tới các route khác). Chỉ cần IP cho một route nên viết hàm `client_ip` nhỏ.

### 2. laurentS/slowapi — `get_remote_address` / `get_ipaddr`

- **Link**: https://github.com/laurentS/slowapi/blob/7779a88222bdaf43b844dbf8131f93fa7d946373/slowapi/util.py
- **Cách làm**: `get_ipaddr` đọc thẳng `X_FORWARDED_FOR`, chính tài liệu của hàm khuyên dùng ProxyHeadersMiddleware cho cách chắc hơn; `get_remote_address` chỉ dùng `request.client.host`.
- **Lấy gì**: Xác nhận lỗi của bản cũ (đọc header không kiểm nguồn) là lỗi đã biết.
- **Không lấy**: Cả thư viện slowapi/limits cho một route; bộ đếm cửa sổ trượt trong RAM đủ cho prod một worker.

### 3. Model và tham số

- Bảng model của Anthropic (skill `claude-api`, cache 2026-11-03): `claude-sonnet-4-20250514` đã ngừng 2026-06-15; Sonnet 5.5 trả 400 với `temperature`/`top_p`/`top_k` khác mặc định; `output_config.effort` nhận `low`–`max`.
- **Lấy gì**: Model `claude-sonnet-5-5` (Sonnet hiện hành, giữ dòng Sonnet mã cũ đã chọn), bỏ `temperature`, `effort = low`, `max_tokens = 8000`, xử lý `stop_reason = refusal`.
- **Không lấy (để sau)**: Chuyển sang SDK `anthropic` và `fallbacks` phía server; cần thêm dependency vào `pyproject.toml`.
