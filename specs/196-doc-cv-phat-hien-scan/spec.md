# Feature Specification: Đọc PDF/DOCX và phát hiện CV scan trong một giây

**Feature Branch**: `feat/final-1112`

**Created**: 2026-12-08

**Status**: Implemented, chờ review (2026-12-08). AC1 và AC2 có test xanh (xem `tdd.md`).

**Input**: GitHub issue [#196](https://github.com/Dyuedu/HaiDoIT/issues/196), task phục vụ story [#119](https://github.com/Dyuedu/HaiDoIT/issues/119).

## Bối cảnh

Màn Cố vấn đọc chữ của CV trên RAM (`haido_core/extract/cv_parser.py`, AD-11). Trước đợt này parser đọc mọi trang của PDF, nên một bản scan dài phải đi hết các trang rồi mới bị báo; giao diện chỉ hiện câu lỗi mà không có đường đi tiếp.

## Quyết định

1. PDF chỉ đọc tối đa `MAX_PDF_PAGES = 10` trang đầu, và dừng sớm khi đã đủ `MAX_DOCUMENT_CHARS` ký tự. CV thật hiếm khi quá vài trang; CV có chữ chỉ sau trang 10 sẽ bị coi là không đọc được (chấp nhận).
2. Không đổi mã lỗi: vẫn 422 `cv_unreadable` với câu có lý do (bản scan, tệp trống) và gợi ý tự chọn kỹ năng.
3. Web: khi lỗi là `cv_unreadable`, dưới thông báo có vùng "Cách tiếp tục khi không đọc được CV": lời mời chọn tệp CV khác và link "Tự chọn kỹ năng trong hồ sơ kỹ năng" tới `/ho-so-ky-nang?role=&level=` (hàm có sẵn `skillProfileHref`, #120/#152). Chọn tệp mới thì vùng này ẩn.

## Scenarios

### AC1: PDF hoặc DOCX đọc được cho ra chữ

- **Given** một PDF có lớp chữ hoặc một DOCX (cả tiếng Việt), **When** gọi `extract_document_chars`, **Then** trả về chữ của tệp (test cũ `test_cv_parser_doc_pdf_co_lop_chu_thanh_cong`, `test_cv_parser_doc_docx_co_tieng_viet_thanh_cong`).

### AC2: CV scan hoặc không đọc được bị báo trong một giây và mời tệp khác hoặc danh sách kỹ năng tự chọn (#120)

- **Given** một PDF 50 trang không có lớp chữ, **When** parser đọc, **Then** ném `UnreadableCvError` trong dưới 1,0 giây (`time.perf_counter`) và chỉ gọi `extract_text` đúng `MAX_PDF_PAGES` lần.
- **Given** tệp đó được gửi tới `POST /api/v1/advisor/roadmap` (JSON hoặc stream), **When** máy chủ xử lý, **Then** trả `cv_unreadable` có câu "tự chọn kỹ năng" trong dưới 1,0 giây.
- **Given** API trả `cv_unreadable`, **When** màn Cố vấn hiện lỗi, **Then** dưới thông báo có lời mời "Chọn tệp CV khác" và link tới `/ho-so-ky-nang?role=backend&level=junior`; lỗi khác (ví dụ 429) không hiện vùng này; chọn tệp khác thì vùng ẩn.
