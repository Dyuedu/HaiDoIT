# Feature Specification: Chrome khởi động chậm không làm mất lượt crawl ITviec, TopCV

**Feature Branch**: `gh-398-chrome-khoi-dong-cham`

**Created**: 2026-12-10

**Status**: Implemented, chờ merge. Đã thử trên VPS bằng image đang chạy với code mới gắn vào (không build image trên VPS). Đợt 2026-12-10 (#400): hành vi và AC của issue này không đổi.

**Input**: Issue #398 (https://github.com/Dyuedu/HaiDoIT/issues/398). Phục vụ #326.

## Bối cảnh

Đêm 10/12/2026 ITviec không có listing: `[!] Dừng phiên cào: Exception: Failed to connect to browser` sau 6 giây, nhưng log in `[itviec] OK`. Đo trên VPS: nodriver 0.50.99 (bản mới nhất) chỉ chờ Chrome mở cổng DevTools khoảng 2,75 s (0,25 s rồi 5 lần × 0,5 s, cứng trong code). Chrome lần chạy nguội mất 2,1–3,9 s (profile ITviec cũ 481 MB: 3,3 s), lần sau khoảng 1 s. Đổi profile mới chạy được vì profile nhỏ và đĩa đã nóng, không phải vì profile hỏng.

## Kịch bản (mỗi AC của #398 một kịch bản)

### AC1 — Chrome không trả lời thì dừng Chrome dở rồi thử lại, tối đa 3 lần, nghỉ tăng dần

1. **Given** lần `uc.start` đầu báo `Failed to connect to browser`, **When** crawler ITviec hoặc TopCV khởi động, **Then** Chrome dở dang của profile đó bị dừng hẳn (chờ thoát, quá 10 s thì kill), khoá được xoá, nghỉ 5 s rồi thử lần 2; lần 2 hỏng thì nghỉ 15 s, thử lần 3.
2. **Given** cả 3 lần đều hỏng, **When** hết lần thử, **Then** Chrome dở của lần cuối cũng bị dừng, lỗi được ném ra như trước.

### AC2 — Dọn cache profile trước mỗi lần mở, giữ cookie và local storage

1. **Given** profile có `Default/Cache`, `Default/Code Cache`, `Default/GPUCache`, `GrShaderCache`, `ShaderCache` và khoá `Singleton*`, **When** crawler mở Chrome, **Then** các thư mục cache và khoá bị xoá; `Cookies`, `Local Storage`, `Preferences` còn nguyên.

### AC3 — Crawl có lỗi thì thoát mã khác 0, pipeline in FAILED

1. **Given** trình duyệt không lên hoặc listing dừng giữa chừng (`error` khác rỗng), **When** crawler kết thúc, **Then** vẫn ghi seen và xuất JSONL như cũ, rồi thoát mã 1; `pipeline.py` in `[itviec] FAILED (exit 1)` và `CRAWL SUMMARY` ghi FAILED.
2. **Given** chỉ có `problems` mềm (trang rỗng, độ phủ thấp) mà không có `error`, **When** crawler kết thúc, **Then** thoát 0 như cũ.

### AC4 — Một nguồn hỏng không chặn các bước sau

1. **Given** ITviec và TopCV thoát 1, **When** `pipeline.py crawl` chạy trong `daily.sh`, **Then** `pipeline.py` vẫn thoát 0, các nguồn sau, redact và ingest vẫn chạy (ingest đã ghi `complete=False` nên không đánh dấu tin biến mất).

## Ngoài phạm vi

- Đưa crawl vào Airflow (issue riêng, sau #398).
- Đổi sang zendriver (fork có thời gian chờ cấu hình được): đổi thư viện chống bot giữa chừng là rủi ro riêng.
