# TDD: Kỹ năng còn thiếu thành việc tiếp theo (#387)

## Lệnh test

- `uv run --frozen pytest -q tests/api/test_gh387_gh389_posting_summary.py` (máy chủ, chung cho #387 và #389)
- `cd web && npx vitest run tests/gh387-gh388-gh389-soi-tin-result.test.tsx` (web, chung cho ba issue)

## Hành vi cần kiểm

1. `next_steps` = kỹ năng thiếu, nhóm rồi tỷ lệ giảm dần.
2. Chỉ kỹ năng hồ sơ thiếu, không giao `cv_first`.
3. Không hồ sơ thì rỗng.
4. Schema từ chối sai thứ tự hay kỹ năng đã có.
5. Web in đúng thứ tự `next_steps`, link `/co-van?role=&level=&skill=`, không có mục khi không hồ sơ.

## Đợt #387 RED (2026-12-08)

- Python: `uv run --frozen pytest -q tests/api/test_gh387_gh389_posting_summary.py` — chạy lần đầu không có module nên lỗi collection; thêm khung `haido_api/posting_summary.py` (ném `NotImplementedError`), chạy lại: **25 failed / 25** cả file; 5 test của #387 đỏ vì `KeyError: 'next_steps'` (route chưa gắn) và `NotImplementedError` (`next_steps_of`).
- Web: `npx vitest run tests/gh387-gh388-gh389-soi-tin-result.test.tsx` — lần đầu không resolve được `result-summary`; thêm khung, chạy lại: **12 failed / 13** cả file; 3 test của #387 đỏ (`view.nextSteps` là `undefined`).

## Đợt #387 GREEN (2026-12-08)

- Python: `uv run --frozen pytest -q tests/api/test_gh387_gh389_posting_summary.py` **25 passed**; `uv run --frozen pytest -q tests/api` **1447 passed, 308 skipped**.
- Web: file mới **13 passed / 13**; cả bộ `npx vitest run` **65 file, 823 passed**. `tsc --noEmit` sạch, `eslint` sạch trên file đã sửa. `ruff check .` sạch. Cổng kiểm: **10/10 PASS**.
- Test cũ sửa theo hành vi mới (ghi rõ trong plan.md): `test_fr28_hinh_envelope_va_ba_muc` (tập khóa), `test_ad22_su_kien_chua_doi_ket_qua_o_230` (bỏ `summary` khi so), 4 test của `test_fr30_fr31_posting_ready_shapes.py` (đổi `market`/`warnings` hợp lệ thì bỏ tóm tắt), danh sách `Ordinal`.
