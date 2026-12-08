# Tasks: Đọc CV và phát hiện scan trong một giây (#196)

Task test đứng trước task code.

- [x] T001 Test: `tests/core/test_cv_parser.py` (`test_gh196_*`), `tests/api/test_gh196_cv_scan_nhanh.py`
- [x] T002 Test: `web/tests/advisor-cv-roadmap.test.tsx` (hai test `#196`)
- [x] T003 Chạy RED, ghi `tdd.md`
- [x] T004 Code: `haido_core/extract/cv_parser.py` (`MAX_PDF_PAGES`)
- [x] T005 Code: `web/app/components/advisor/cv-advisor-form.tsx` (vùng mời tệp khác và link hồ sơ kỹ năng)
- [x] T006 Chạy GREEN, `ruff`, `tsc`, ghi `tdd.md`; ghi đợt 2026-12-08 cho các issue cũ đụng cùng file
