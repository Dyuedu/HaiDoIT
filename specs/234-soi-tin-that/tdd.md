# TDD: Soi tin dán có số thật

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Test viết và sửa trước, chạy cho thấy đỏ, rồi mới sửa code.

Ngày: 2026-12-05. Môi trường: Git Bash, `PYTHONUTF8=1`, Postgres test cổng 5433 (`HAIDO_TEST_DATABASE_URL`).

## Lệnh

```text
uv run pytest -q tests/api/test_fr28_posting_check.py tests/api/test_gh234_soi_tin_stat.py tests/api/test_ad17_meta_nguon_stat.py tests/deploy/test_gh230_posting_nguon_prod.py tests/tools/test_fr22_tat_dinh.py
uv run pytest -q tests/api
uv run pytest -q --ignore=tests/api
uv run ruff check .
uv run python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24
```

## Các hành vi

1. (`test_gh234_soi_tin_stat.py`) `have` đúng/sai theo hồ sơ; không hồ sơ thì `have` và `level` null (#234 AC1).
2. Nhóm `core/common/specific` theo θ của snapshot; kỹ năng không có dòng là `specific` tỷ lệ 0; ô dưới ngưỡng là `not_enough_data` (#234 AC2).
3. `cv_first` đúng tập "đã lưu và tin nêu", theo thứ tự `skills`; rỗng khi không hồ sơ (#235 AC1).
4. Cấp không có ô hoặc `n = 0` hoặc `unknown` quay về ô mọi cấp kèm `fallback_label`; vai trò không có ô là 404 `unknown_cell`.
5. `meta`: ngày snapshot, `theta_version`, `min_sample`, `n` của ô, nguồn; `market` và `warnings` vẫn `not_ready`.
6. Cùng đáp án với bản giả (cùng tỷ lệ), `StatMarket` và `FakeMarket` dùng chung `build_match`; trọng số và `config_version` từ cấu hình (FR-28).
7. (`test_ad17_meta_nguon_stat.py`, `test_gh230_posting_nguon_prod.py`) `stat` trả 200 có `meta`, không còn 503; `CheckUnavailable` vẫn khác `UnknownCell`.
8. (`test_fr22_tat_dinh.py`) Cổng FR-22 chạy `build_match` hai lần và với đầu vào xếp lại, ở hai `PYTHONHASHSEED`; FAIL khi khác; chi tiết PASS chỉ còn hoãn "signals, insight sentences".

## RED (2026-12-05, trước khi sửa code)

Chạy năm file ở lệnh đầu sau khi tạm cất code sản xuất (`git stash` của `haido_api`, `tools`, `deploy`), chỉ còn test mới:

- **27 failed, 55 passed.**
- 15 test của `test_gh234_soi_tin_stat.py` đỏ (`StatMarket.posting_check` còn ném `CheckUnavailable`, response là 503 thay vì 200 hoặc 404): đã có/thiếu, nhóm, `cv_first`, quay về, 404, meta, `market`/`warnings`, cùng đáp án với bản giả, và `sm.build_match` chưa tồn tại trong `stat_market`.
- 2 test của `test_ad17_meta_nguon_stat.py` đỏ: `posting-check` vẫn 503, test mới đòi 200 và 404.
- 1 test của `test_gh230_posting_nguon_prod.py` đỏ: prod vẫn trả 503 `check_unavailable`.
- 9 test của `test_fr22_tat_dinh.py` đỏ: chi tiết cổng còn "match level, signals, insight sentences"; chưa có `_fr22_match_probe` và phép kiểm mức khớp.

## GREEN (2026-12-05)

- Lần chạy đầu của năm file còn 5 đỏ do giả định sai của chính test (mã ô quay về là `vn.backend`, không phải `vn.backend.all`; ô dưới ngưỡng cần thêm ô mọi cấp; `meta.sources` là danh sách chuỗi; dữ liệu đối chiếu với bản giả phải đặt `n_scanned = n`). Sửa test, thêm một test ô cấp `n = 0`: `test_gh234_soi_tin_stat.py` 16 passed, năm file 83 passed.
- `docs/api/openapi.json` sinh lại (`HAIDO_UPDATE_OPENAPI=1`): chỉ đổi mô tả 503.
- `uv run pytest -q tests/api`: 1095 passed, 1 failed ở lần chạy đầu (`test_ad17_openapi_da_commit_khop_voi_code`: `docs/api/openapi.json` lệch mô tả 503); sinh lại file, chạy lại `test_ad17_routes.py` 101 passed.
- `uv run pytest -q --ignore=tests/api`: 1475 passed.
- `uv run ruff check .`: All checks passed (sau `--fix` hai import thừa).
- Cổng: 10 gates: 10 pass, 0 skipped, 0 failed. FR-22 nêu "match level (build_match twice and reordered)" và chỉ còn hoãn "signals, insight sentences".

## Đợt review (2026-12-05)

Lý do: reviewer (Sonnet) thấy hai điều.

1. `_posting_rates` của `StatMarket` có nhánh quay về riêng, kèm nhãn "Chưa có số riêng…", nhưng nhánh này không bao giờ chạy. `skill_rates` đã tự quay về ô mọi cấp bằng `CellSelector` và gắn nhãn của nó, nên chỉ raise `UnknownCell` khi ô mọi cấp cũng không có. Ba test quay về cũ vẫn xanh mà không chạy nhánh đó.
2. `skill_rates` bỏ kỹ năng dưới θ_common (dải RARE) khỏi `rows`, nên `build_match` thấy "không có dòng" và hiện tỷ lệ 0. Trong khi đó ô có tỷ lệ thật, ví dụ git 3/60 = 0.05.

Thay đổi:
- Bỏ `_posting_rates`. `posting_check` gọi thẳng `skill_rates`, nên ô và nhãn quay về giống hệt `skill-rates` (màn hồ sơ kỹ năng).
- `build_match` nhận thêm `raw_rates`, tùy chọn: tỷ lệ mọi kỹ năng của cùng ô. Bản thật đọc nó bằng `_skill_rate_rows`, như `learning_path`. Bản giả không truyền, nên giữ nguyên.

Hai test mới trong `tests/api/test_gh234_soi_tin_stat.py`:
- `test_gh234_review_ky_nang_duoi_theta_common_hien_ty_le_that_khong_phai_0`
- `test_gh234_review_quay_ve_dung_nhan_va_o_cua_skill_rates`

RED (chạy thật, trước khi sửa code): `uv run pytest -q tests/api/test_gh234_soi_tin_stat.py` → 1 failed, 17 passed.
- Test tỷ lệ đỏ: `assert 0.0 == 0.05`.
- Test nhãn quay về xanh ngay từ đầu, đúng như dự kiến: nó chỉ là lưới an toàn khi xóa nhánh chết, vì nhánh đó vốn không chạy.

GREEN:
- `test_gh234_soi_tin_stat.py`, `test_fr28_posting_check.py`, `test_ad17_meta_nguon_stat.py`, `tests/deploy/test_gh230_posting_nguon_prod.py`, `tests/tools/test_fr22_tat_dinh.py` và `test_ad17_routes.py` → 186 passed.
- `ruff check` sạch.
- Toàn bộ suite: xem dòng dưới.
- Toàn bộ suite, chạy 2026-12-05 thành hai phần:
  - `uv run pytest -q tests/api` → 1098 passed trong 72 giây.
  - `uv run pytest -q --ignore=tests/api` → 1475 passed.
    - Phần này mất 2555 giây, nhưng 2033 giây trong đó là một lần treo của `test_dat20_snapshot_da_chot_thi_tu_choi_va_giu_nguyen[published]`.
    - Chạy lại riêng file đó hai lần: 10 passed trong khoảng 26 giây; test chậm nhất trong file khoảng 3 giây.
    - Đây là treo một lần (máy ngủ hoặc Docker), không phải lỗi.
- Gates: 10 pass, 0 skipped, 0 failed.

## Đợt CI (2026-12-06)

Lý do: trên PR #375, job "Architecture gates (AD-24)" đỏ, vì `FR-22: build_match crashed: ModuleNotFoundError: No module named 'pydantic'`. Job này chạy cổng bằng Python trơn, trong khi phần mức khớp mới gọi `build_match`, mà hàm này cần pydantic. Ở máy, cổng xanh vì chạy bằng `uv run`.

- **Tái hiện ở máy:** chạy `python tools/gates/check_gates.py --require FR-22` bằng Python không có pydantic → FR-22 FAIL, đúng lỗi của CI.
- **Test mới:** `tests/tools/test_fr22_tat_dinh.py::test_gh234_ci_gates_job_runs_with_project_dependencies`. Job cổng phải có `astral-sh/setup-uv`, `uv sync --locked`, và chạy `uv run python tools/gates/check_gates.py`.
- **RED:** `uv run pytest -q tests/tools/test_fr22_tat_dinh.py` → 1 failed, 29 passed.
- **Sửa:** `.github/workflows/ci.yml`, job `gates`: thay `setup-python` bằng `setup-uv` cùng phiên bản ghim với job Python; thêm `uv sync --locked`; chạy cổng bằng `uv run`.
- **GREEN:**
  - `uv run pytest -q tests/tools/` → 210 passed, 8 skipped;
  - gates → 10 pass, 0 skipped, 0 failed.

## Đợt #232 (2026-12-06)

Lý do: #232 sửa `deploy/compose.prod.yml` và `tests/conftest.py` (autouse bỏ khóa Claude, tắt trần lượt tin dán), chung file với issue này. Hành vi và AC của #234, #235 không đổi; test cũ xanh. RED/GREEN: `specs/232-doc-tin-mo-hinh/tdd.md`.

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/api/test_ad17_meta_nguon_stat.py`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`check_gates`, `openapi.json`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/posting_match.py` (thêm `build_market`; `build_match` không đổi), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#124 AC4): ghép vào màn Soi tin; `warnings` của `posting-check` dựng bằng `posting_warnings.build_warnings` ở cả nguồn giả và `stat`; mục chờ "đang hoàn thiện" bỏ khỏi `posting-view.ts`. Xem `specs/124-soi-tin-chi-xem-so-sanh/`.

- Đợt 2026-12-08 (#387, #388, #389): route `posting-check` gắn `next_steps` và `summary` sau khi nguồn trả (#387, #389), nên nguồn `stat` cũng có mà không sửa `stat_market.py`.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3). Câu "`market` vẫn `not_ready`" của đợt #234 chỉ còn đúng với snapshot tính trước 0018 (test `test_gh234_market_va_warnings_van_not_ready` không có hàng phân bố nên vẫn xanh); AC của #234 (mục `match`) không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/openapi.json`, `haido_api/posting_match.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
