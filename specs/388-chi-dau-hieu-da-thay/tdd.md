# TDD: Chỉ dấu hiệu đã tìm thấy đứng đầu (#388)

## Lệnh test

- `uv run --frozen pytest -q tests/api/test_gh387_gh389_posting_summary.py` (máy chủ, chung cho #387 và #389)
- `cd web && npx vitest run tests/gh387-gh388-gh389-soi-tin-result.test.tsx` (web, chung cho ba issue)

## Hành vi cần kiểm

1. Dấu hiệu kích hoạt đứng đầu, kèm trích dẫn.
2. Chi tiết có gộp một dòng; chi tiết thiếu liệt kê.
3. Dấu hiệu không kích hoạt / chưa đánh giá được gộp một dòng đóng sẵn, mở được.
4. Không cụm cấm, câu không chữ số, tất định.

## Đợt #388 RED (2026-12-08)

- Web: `npx vitest run tests/gh387-gh388-gh389-soi-tin-result.test.tsx` — **12 failed / 13** cả file; khối #388: 3 đỏ (AC1: tiêu đề h2 đầu là "Chi tiết thường có"; AC2, AC3: `view.missing`, `view.others` là `undefined`), 1 xanh ngay (AC4: bộ câu rỗng vì `present`, `others` chưa có, và tính tất định đã đúng từ #126) — test này chỉ thật sự kiểm sau GREEN.

## Đợt #388 GREEN (2026-12-08)

- Python: `uv run --frozen pytest -q tests/api/test_gh387_gh389_posting_summary.py` **25 passed**; `uv run --frozen pytest -q tests/api` **1447 passed, 308 skipped**.
- Web: file mới **13 passed / 13**; cả bộ `npx vitest run` **65 file, 823 passed**. `tsc --noEmit` sạch, `eslint` sạch trên file đã sửa. `ruff check .` sạch. Cổng kiểm: **10/10 PASS**.
- Test cũ sửa theo hành vi mới (ghi rõ trong plan.md): `web/tests/fr31-gh126-warning-checklist.test.tsx` (2 test đọc `unrated`, nay đọc `others`).

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
