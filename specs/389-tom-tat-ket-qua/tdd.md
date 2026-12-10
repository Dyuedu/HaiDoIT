# TDD: Tóm tắt ở đầu kết quả Soi tin (#389)

## Lệnh test

- `uv run --frozen pytest -q tests/api/test_gh387_gh389_posting_summary.py` (máy chủ, chung cho #387 và #389)
- `cd web && npx vitest run tests/gh387-gh388-gh389-soi-tin-result.test.tsx` (web, chung cho ba issue)

## Hành vi cần kiểm

1. Có hồ sơ: cốt lõi có/tổng = `match.groups[core]`.
2. Không hồ sơ: `no_profile`, không đếm.
3. Số dấu hiệu = số `triggered`.
4. Lương chép cờ `market.salary`.
5. Mức đòi hỏi theo ngưỡng 75/25 (9 ca).
6. `market` `not_ready` thì `demand`, `pay` là `not_ready`.
7. Thiếu dữ liệu nói rõ (`not_enough_data`, `not_ready`).
8. Schema từ chối tóm tắt lệch.
9. Ngưỡng đọc từ `rules.toml`, sai là `ConfigError`.
10. `attach` tất định, route luôn gắn.
11. Web: bốn dòng, khối đầu tiên, in cờ không so lại, câu không chữ số, không khuyên nộp, #124 AC4 giữ nguyên.

## Đợt #389 RED (2026-12-08)

- Python: `uv run --frozen pytest -q tests/api/test_gh387_gh389_posting_summary.py` — sau khi có khung module: **25 failed / 25** cả file; 20 test của #389 đỏ: 12 `NotImplementedError` (`demand_of`, `build_summary`, `attach`, `load_summary_thresholds`) và 8 `KeyError: 'summary'` (route chưa gắn) — tổng hai issue 13 `NotImplementedError` + 12 `KeyError`.
- Web: `npx vitest run tests/gh387-gh388-gh389-soi-tin-result.test.tsx` — **12 failed / 13** cả file; 6 test của #389 đỏ (`buildSummaryView` ném "chưa làm"; màn không có khối "Tóm tắt").

## Đợt #389 GREEN (2026-12-08)

- Python: `uv run --frozen pytest -q tests/api/test_gh387_gh389_posting_summary.py` **25 passed**; `uv run --frozen pytest -q tests/api` **1447 passed, 308 skipped**.
- Web: file mới **13 passed / 13**; cả bộ `npx vitest run` **65 file, 823 passed**. `tsc --noEmit` sạch, `eslint` sạch trên file đã sửa. `ruff check .` sạch. Cổng kiểm: **10/10 PASS**.
- Test cũ sửa theo hành vi mới (ghi rõ trong plan.md): `test_fr28_hinh_envelope_va_ba_muc` (tập khóa), `test_ad22_su_kien_chua_doi_ket_qua_o_230` (bỏ `summary` khi so), 4 test của `test_fr30_fr31_posting_ready_shapes.py` (đổi `market`/`warnings` hợp lệ thì bỏ tóm tắt), danh sách `Ordinal`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
