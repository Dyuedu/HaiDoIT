# TDD: Đọc CV và phát hiện scan trong một giây (#196)

## Lệnh test

```bash
uv run --frozen pytest -q tests/core/test_cv_parser.py tests/api/test_gh196_cv_scan_nhanh.py tests/api/test_gh203_cv_15_giay.py tests/api/test_gh204_cv_rieng_tu.py tests/api/test_fr12_cv_gaps.py
cd web && npx vitest run tests/advisor-cv-roadmap.test.tsx tests/cv-gap-triage.test.tsx
```

(Lệnh chạy chung với #203 và #204 vì cùng đợt.)

## Danh sách hành vi

1. PDF 50 trang không có chữ: `UnreadableCvError` trong dưới 1,0 giây (`test_gh196_pdf_scan_50_trang_bao_unreadable_trong_1_giay`).
2. Parser chỉ gọi `extract_text` đúng `MAX_PDF_PAGES` (≤ 10) lần (`test_gh196_pdf_dai_chi_doc_toi_da_so_trang_tran`).
3. API JSON và stream trả `cv_unreadable` có "tự chọn kỹ năng" trong dưới 1,0 giây (`test_gh196_cv_scan_dai_bao_cv_unreadable_trong_1_giay[False/True]`).
4. Web: `cv_unreadable` hiện lời mời "Chọn tệp CV khác" và link `/ho-so-ky-nang?role=backend&level=junior`; chọn tệp khác thì ẩn; lỗi 429 không hiện.
5. AC1 giữ nguyên: test đọc PDF/DOCX cũ trong `tests/core/test_cv_parser.py`.

## RED 2026-12-08

- pytest (lệnh trên): **5 failed, 15 passed, 1 skipped**. Của #196: 1 fail, `test_gh196_pdf_dai_chi_doc_toi_da_so_trang_tran` (`AttributeError`: chưa có `MAX_PDF_PAGES`; parser đọc cả 50 trang). Bốn fail còn lại thuộc #203. Hai test thời gian của #196 (parser và API) đã xanh ngay ở RED: pypdf không giải mã ảnh nên PDF trắng 50 trang chỉ mất khoảng 0,014 giây; giữ hai test này làm chốt chặn hồi quy. 1 skipped là test bảng của #204 (không có `HAIDO_TEST_DATABASE_URL`).
- vitest: **1 failed, 16 passed**. Fail: `#196 CV scan: dưới thông báo có lời mời...` không tìm thấy vùng "Cách tiếp tục khi không đọc được CV" (màn chỉ hiện câu lỗi).

## GREEN 2026-12-08

- Code: `MAX_PDF_PAGES = 10` trong `cv_parser.py`; vùng mời tệp khác và link `skillProfileHref(role, level)` trong `cv-advisor-form.tsx`.
- pytest (lệnh trên cộng `tests/api/test_advisor_roadmap.py tests/api/test_ad11_tai_cv_khong_file_tam.py`): **83 passed, 1 skipped**.
- vitest hai tệp: **17 passed**; toàn bộ web: **776 passed**; `npx tsc --noEmit -p .` sạch; `ruff check .` sạch.
- Toàn bộ `tests/core tests/api`: 1653 passed, 295 skipped, 20 failed, cả 20 ở `tests/core/test_gh108_cv_injection.py` (tệp chưa track của tác nhân khác đang làm #108, không thuộc đợt này).
