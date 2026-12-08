# Implementation Plan: Đọc CV và phát hiện scan trong một giây (#196)

**Input**: `specs/196-doc-cv-phat-hien-scan/spec.md`

## Tóm tắt

Giới hạn số trang PDF được đọc để bản scan dài bị báo nhanh; màn Cố vấn đưa người dùng tới tệp khác hoặc hồ sơ kỹ năng khi CV không đọc được. Không bảng, không đổi schema API.

## File code

- `haido_core/extract/cv_parser.py`: `MAX_PDF_PAGES`, vòng đọc trang có trần và dừng khi đủ ký tự.
- `web/app/components/advisor/cv-advisor-form.tsx`: trạng thái `unreadable`, vùng "Cách tiếp tục khi không đọc được CV" với `skillProfileHref(role, level)`.

## File test

- `tests/core/test_cv_parser.py`: PDF 50 trang trong 1 giây, đếm số trang đã đọc.
- Mới: `tests/api/test_gh196_cv_scan_nhanh.py` (JSON và stream, dưới 1 giây).
- `web/tests/advisor-cv-roadmap.test.tsx`: lời mời và link khi `cv_unreadable`, không hiện với lỗi khác.
