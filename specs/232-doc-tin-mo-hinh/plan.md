# Implementation Plan: Đọc tin dán bằng model

**Branch**: `gh-232-doc-tin-mo-hinh` | **Date**: 2026-12-06 | **Spec**: [spec.md](spec.md)

**Input**: `specs/232-doc-tin-mo-hinh/spec.md`

## Summary

`ModelPostingReader` thay `raise PostingReadRefused(503)`: dựng prompt (chữ dán chỉ ở tin nhắn người dùng, giữa hai dòng đánh dấu ngẫu nhiên), gọi cổng duy nhất với JSON Schema, kiểm hình theo schema, bỏ kỹ năng và trích dẫn không có trong chữ, null số không truy được, dựng `PostingReadData` strict, tự điền dấu vết. Trần lượt theo IP là dependency của route. Cổng nhận `output_schema`, và `load_gate_config` nhận bảng con. Ba nhóm test mới: trần lượt, đọc bằng model cùng bộ thử injection, bảng AC của #124.

## Technical Context

Python, FastAPI, httpx (chỉ trong `gate.py`), pydantic. Không đổi schema CSDL, migration, fixture web, OpenAPI.

## Files

```text
haido_core/extract/gate.py                  (output_schema, load_gate_config(section=), connect_timeout_seconds chỉ của [posting_read], total_deadline_seconds)
config/extract.toml                         ([posting_read] gồm connect_timeout_seconds, extract_config_version 2026-12-06.1)
haido_api/posting_read.py                   (ModelPostingReader, schema, prompt, kiểm lại; hạn tổng bằng luồng + future.result; truy số, mã kỹ năng ngắn, trích dẫn, kênh liên hệ; FakePostingReader dùng chung _not_a_posting)
haido_api/rate_limit.py                     (POSTING_LIMITER, check_posting_rate_limit, HAIDO_POSTING_RATE_LIMIT)
haido_api/routes/posting.py                 (dependencies=[Depends(check_posting_rate_limit)], docstring)
deploy/compose.prod.yml                     (ANTHROPIC_API_KEY, HAIDO_POSTING_RATE_LIMIT; chú thích hết "chưa cài đặt")
deploy/compose.demo.yml, deploy/compose.loadtest.yml (chỉ chú thích)
deploy/vps-deploy.sh                        (warn_if_no_claude_key: cảnh báo không chặn khi ANTHROPIC_API_KEY trống, không in giá trị)
deploy/.env.example                         (chú thích khóa)
tests/conftest.py                           (autouse: bỏ khóa Claude, tắt trần lượt tin dán, đặt lại bộ đếm)
tests/fixtures/posting_injection.json       (mới, 33 ca)
tests/api/test_gh231_posting_rate_limit.py  (mới)
tests/api/test_gh232_model_reader.py        (mới: schema, cổng, lỗi, prompt, chống bịa, AD-11, bộ thử injection, #238)
tests/api/test_gh239_soi_tin_ac.py          (mới: bảng AC của #124)
tests/deploy/test_gh232_prod_khoa_claude.py (mới; thêm cảnh báo khóa trống của vps-deploy.sh)
tests/api/test_fr26_posting_read.py         (đổi tên test 503 khi không có khóa, xóa khóa khỏi môi trường test)
tests/deploy/test_gh230_posting_nguon_prod.py (chỉ docstring)
web/tests/gh237-soi-tin-view.test.ts        (thêm test riêng cho danh sách "Nên đưa lên đầu CV", #124 AC3)
specs/232-doc-tin-mo-hinh/*, specs/230-hinh-soi-tin/*, specs/350-cong-extract-duy-nhat/*, specs/309-prod-khong-doc-du-lieu-gia/*, specs/234-soi-tin-that/* (ghi đợt)
```

## Rủi ro

- Giới hạn schema của structured outputs (cỡ, số enum, số trường tùy chọn) chưa thử với Haiku 5.5 thật. Schema đã bỏ union và ràng buộc số để giảm rủi ro; nếu API từ chối, 400 thành 502 `read_failed` và cách lui là đổi enum kỹ năng thành chuỗi (máy chủ đã kiểm sẵn, chỉ cần `build_posting_schema(skill_enum=False)`).
- Thời gian chờ của httpx tính theo từng pha, không phải tổng. Đã thêm hạn tổng 12 giây cho cả lần gọi (luồng riêng + `future.result(timeout)`, và đọc theo khối cùng hạn để luồng tự dừng); kết nối ≤ 3 giây chỉ của `[posting_read]`. Số đo thật chờ deploy (`tdd.md`).
- Prod chưa truyền `ANTHROPIC_API_KEY` vào container api trước đợt này (cố vấn CV cũng chạy chế độ không model ở prod); đợt này thêm tham chiếu `${ANTHROPIC_API_KEY:-}`. Người triển khai phải đặt giá trị ở `.env` của máy chủ; cố vấn CV sẽ bắt đầu gọi model thật khi khóa có mặt (`HAIDO_ADVISOR_MODE` mặc định `auto`).
- **Đặt khóa cũng làm cố vấn #350 bắt đầu gọi model có tính phí ngay**, không chỉ Soi tin: người triển khai cần biết trước khi đặt `ANTHROPIC_API_KEY` ở máy chủ. `deploy/vps-deploy.sh` cảnh báo (không chặn) khi khóa trống để không lên prod mà Soi tin âm thầm trả 503.
