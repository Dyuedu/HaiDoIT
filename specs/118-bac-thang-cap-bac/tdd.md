# TDD: Bậc thang cấp bậc (#118)

## Lệnh test

```bash
export HAIDO_TEST_DATABASE_URL=postgresql+psycopg://<user>:<mật khẩu>@127.0.0.1:5433/haido_test   # cổng 5433, DB haido_test
uv run pytest -q tests/api/test_gh118_level_ladder_builder.py tests/api/test_gh118_level_ladder.py \
  tests/api/test_gh118_level_ladder_stat.py tests/tools/test_gh118_ad7.py \
  tests/api/test_ad17_ordinal_allowlist.py tests/api/test_ad17_routes.py tests/api/test_ad17_meta_nguon_stat.py tests/api/test_ad17_web_fixtures.py
```

Chạy riêng từng nhóm: `tests/api`, `tests/steps tests/db tests/tools tests/domain`, phần còn lại (`--ignore` bốn thư mục trên); không chạy hai pytest cùng lúc vì dùng chung `haido_test`.

## Danh sách hành vi

1. Sáu cấp theo thứ tự của `[labels.level]` trừ `unknown`, năm bước liền kề (`test_ad17_gh118_thang_la_sau_cap_*`).
2. AC1: số tin mỗi cấp từ `seniority_mix`, thiếu khóa là 0, không bị ẩn dưới 30, `n_total` gồm cả tin chưa ghi cấp (`*_ac1_*`).
3. AC2 và AC3: bước `ok` khi `n_scanned` của cả hai cấp từ 30 (29/30 và 30/30, cấp có 31 tin mà 29 đã quét), không thì `not_enough_data` với `skills` rỗng (`*_ac2_ac3_*`, `*_ac3_*`).
4. Kỹ năng tăng: chỉ tỷ lệ cấp trên lớn hơn; xếp theo mức tăng giảm dần, tỷ lệ cấp trên giảm dần, mã tăng dần; tối đa 5; ok mà rỗng; kỹ năng thiếu ở cấp dưới là 0; mã ngoài từ vựng bị bỏ trước khi cắt (`test_ad5_gh118_*`).
5. AD-22: hai `Stat` `skill_rate` của ô hai cấp, không có hiệu trong response (`test_ad22_gh118_*`).
6. AD-17: `meta.cells` có ô vai trò và ô từng cấp với `n` và `skill_count`, `insufficient_by_measure` khớp, `Envelope` kiểm số đếm; `n_scanned > count`, tỷ lệ ngoài 0..1, `n_scanned` không thống nhất là lỗi; cấp lạ trong `seniority_mix` bị bỏ và ghi cảnh báo (đợt sửa review) (`test_ad17_gh118_*`).
7. API (giả và thật): `all`, mã lạ, thiếu `role` là 422; chưa có snapshot hoặc vai trò không có ô: 404 `unknown_cell`; snapshot `open` không đọc được; MỘT snapshot, của `skill-rates`, không trộn bản cũ.
8. AD-7: đường đọc không `MAX/MIN/SUM/AVG/COUNT/GROUP BY`, không nhắc `job_*`; SQL thực chạy chỉ chạm `stat_*` (`tests/tools/test_gh118_ad7.py`, `test_ad7_gh118_api_chi_doc_stat_*`).
9. AC4 (cập nhật 2026-12-09, #191): `levels[].pay`, xem `specs/191-luong-theo-cap/tdd.md`; AC5: không có trường thời gian hay xác suất.
10. Fixture web sinh từ API giả và so bằng nhau (`tests/api/test_ad17_web_fixtures.py`).
11. Web: xem mục "Web".

## RED (2026-12-08)

**Thừa nhận (sửa 2026-12-08):** code backend và code web được viết TRƯỚC test của chúng; RED dưới đây không phải RED theo đúng nghĩa TDD (viết test, thấy đỏ, rồi mới code) mà được tạo ra bằng cách gỡ code ra rồi chạy test. Bản mô tả gốc ("chỉ bỏ `haido_api/level_ladder.py` và schema") còn thiếu: `fake_market.py` và `stat_market.py` import `level_ladder` ở đầu file nên thực tế đã phải gỡ cả phần nối của chúng, route, `market_source.py`; không còn dấu vết của lần đó. RED thật được dựng lại ở "Đợt 2026-12-08 sửa review" bên dưới. Với web, RED "module không resolve" không chứng minh hành vi nào.

Mô tả gốc: chạy thật, đã bỏ tạm `haido_api/level_ladder.py` và phần schema mới (khôi phục `haido_api/schemas/market.py` từ `HEAD`), giữ lại khóa `level_ladder` của `fake_market.json` (dữ liệu). Có Postgres, chạy tám file (bốn file mới và bốn file AD-17 đã sửa) với `--continue-on-collection-errors`:

- **38 failed, 170 passed, 1 error khi collection.**
- 1 error: `tests/api/test_gh118_level_ladder_builder.py` không import được (`ModuleNotFoundError: haido_api.level_ladder`); mọi test của file này chưa chạy được.
- `test_gh118_level_ladder.py` 12 failed và `test_gh118_level_ladder_stat.py` 15 failed: route `/api/v1/level-ladder` chưa có (404 thay vì 200) hoặc `FakeMarket`/`StatMarket` chưa có `level_ladder`.
- `tests/tools/test_gh118_ad7.py` 3 failed: chưa có `level_ladder`, `_ladder_*` ở `stat_market.py` và `haido_api/level_ladder.py`.
- `test_ad17_routes.py` 3 failed (route chưa có ở `SAMPLE_QUERY`/openapi/AD-17), `test_ad17_meta_nguon_stat.py` 2 failed (route chưa có ở nguồn thật), `test_ad17_ordinal_allowlist.py` 1 failed (allowlist nêu `LadderLevel.count`, `LadderLevel.n_scanned`, `LevelLadderData.n_total` mà schema chưa có), `test_ad17_web_fixtures.py` 2 failed (chưa có file fixture `level-ladder-*.json`).

Sau khi nối đủ, các đỏ còn lại lúc dựng (đã sửa trong cùng đợt, không phải RED của hành vi): `zip(strict=True)` sai độ dài trong validator schema; test AC4 quét cả `meta` nên gặp chữ "salary" trong ghi chú độ phủ (thu hẹp về `data`); `test_ad17_display_chi_do_suppression_for_quyet` đòi mọi route có Stat nên bỏ ca `data_engineer`; `test_ad17_meta_nguon_stat` đỏ 500 vì dữ liệu mẫu có ô cấp `junior` đã quét 60 mà ô mọi cấp không có cơ cấu cấp (`n_scanned > count`): sửa dữ liệu mẫu cho khớp thực tế; `openapi.json` cần sinh lại (`HAIDO_UPDATE_OPENAPI=1`).

## GREEN (2026-12-08)

Sau khi có `haido_api/level_ladder.py`, schema, route, `FakeMarket.level_ladder`, `StatMarket.level_ladder` và fixture web, chạy cuối đợt (sau mọi sửa, kể cả sửa import theo ruff):

- Bốn file mới của #118 xanh (tính trong các số dưới đây).
- `tests/api`: **1603 passed**.
- `tests/steps tests/db tests/tools tests/domain`: **1180 passed**.
- Phần còn lại (`tests` bỏ `api`, `steps`, `db`, `tools`, `domain`): **464 passed**.
- `uv run ruff check haido_api haido_core tests`: All checks passed.
- `uv run python tools/gates/check_gates.py`: 10 gates, 10 pass, 0 failed.
- alembic: không đổi head (`0017_haido_skill_pairs`), không migration mới.
- `docs/api/openapi.json` sinh lại bằng `HAIDO_UPDATE_OPENAPI=1`; `tests/api/test_ad17_routes.py` so khớp.

## Web

Lệnh: `cd web && npx vitest run tests/gh118-level-ladder-view.test.ts tests/gh118-level-ladder-screen.test.tsx`. Fixture chỉ dùng `tests/fixtures/level-ladder-backend.json` (2 bước ok, 3 bước chưa đủ mẫu) và `level-ladder-data_engineer.not-enough.json` (cả năm bước chưa đủ mẫu); ca "ok mà rỗng" dựng trong test bằng cách sao chép fixture rồi xóa `skills` của một bước.

Hành vi (25 test, tên mang mã AD/AC):
1. AC1: sáu dòng Intern..Lead đúng thứ tự với "<count> tin"; bảng có caption, `th` cột và `th` hàng; tiêu đề "Từ Intern lên Lead: <vai trò>" và câu dẫn với `n_total`.
2. AC2: bước ok liệt kê "<kỹ năng>: <dưới> → <trên>", tối đa 5, đúng thứ tự API; ok mà rỗng ghi "Không có kỹ năng nào tăng tỷ lệ ở bước này."
3. AC3: "Chưa đủ dữ liệu" kèm "(<Cấp> <X>/30)" cho từng cấp dưới ngưỡng (X là `n_scanned`); vai trò không cấp nào đủ mẫu có đủ năm bước chưa đủ.
4. AD-22: đổi `count`, `n_total`, `value` trong reply thì chữ đổi theo; không có chữ "chênh lệch" nào.
5. AC5: cả hai trang có câu "không phải dự đoán" và không chứa từ nào trong danh sách cấm của hợp đồng (gồm "năm", "tháng", "thời gian", "khả năng", "xác suất" và các cụm tần suất FR-23).
6. AD-17: vai trò lạ, thiếu, `all` không gọi API và không in mã lạ; lỗi mạng có "Thử lại" và bấm thì tải lại; `unknown_cell` không có nút; envelope sai hợp đồng (sai vai trò, thiếu cấp, sai thứ tự, thiếu bước, ok dưới ngưỡng, not_enough đủ mẫu, quá 5 kỹ năng, count âm) là `unreadable`.
7. Liên kết "Xem từ Intern lên Lead" ở hồ sơ kỹ năng tới `/bac-thang-cap-bac?role=backend`.

### RED (web)

Chạy với `web/lib/level-ladder*.ts`, `web/app/bac-thang-cap-bac/`, `web/app/components/level-ladder/` và liên kết ở `skill-profile-screen.tsx` chưa có (đặt tạm ra ngoài cây thư mục sau khi viết xong, vì code đã soạn trước test; test chưa sửa gì):
- 2 file test failed, 0 test chạy: Vite không resolve được `@/lib/level-ladder`, `@/lib/level-ladder-view` (file view) và `@/app/bac-thang-cap-bac/page` (file screen). Mọi hành vi trên chưa chạy được.

### GREEN (web)

Trả code về chỗ cũ: 24/25 test xanh, 1 đỏ do chính test viết sai nhãn mong đợi ("Data Engineer" thay vì nhãn thật "Kỹ sư dữ liệu" của `roleLabel`); sửa nhãn trong test, không đổi code. Sau đó 25/25 xanh.
- `npx vitest run`: 60 file, **764 passed**. `npx tsc --noEmit` sạch (sau khi sửa một lỗi `possibly undefined` trong view). `npm run lint` sạch. `npm run build` ra route `/bac-thang-cap-bac`.
- Không test cũ nào phải sửa: liên kết mới ở hồ sơ kỹ năng không làm test #117 hay #152-#154 đỏ.

## Đợt sửa các issue cũ

Mã và test dùng chung của 41 issue cũ có thư mục `specs/` được sửa chỉ để thêm: mục "Đợt 2026-12-08 (#118)" ở `plan.md` và `tdd.md`, và một câu ở dòng `Status` (hoặc cuối) của `spec.md`. AC của các issue cũ không đổi (mọi thay đổi chỉ thêm route, schema, khóa fixture và ca test). Issue có file bị sửa mà chưa có thư mục `specs/` (phải ghi vào mô tả PR): #2, #46, #93, #113, #140, #162, #235, #259, #263. Ngoài ra #175 và #179 do thư mục của #115 bao (`specs/115-ngoai-ngu-theo-vai-tro`), #184 và #187 do thư mục của #117 bao (`specs/117-ky-nang-di-cung`): cũng ghi tên trong mô tả PR. `specs/cv-advisor-roadmap/` (plan và tdd) cũng có đợt "2026-12-08 (#118)" vì nó nhắc `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `tests/api/test_ad17_routes.py`.

## Đợt 2026-12-08 sửa review

Lý do: review của story #118 nêu tám điểm. Ngưỡng bước (cổng theo `n_scanned` của từng cấp) KHÔNG đổi, chờ người dùng quyết riêng.

### Danh sách sửa

1. AC5 và tên kỹ năng (web và API): `time_management` có `name_vi` "Quản lý thời gian" chứa chữ cấm "thời gian"; AC5 cấm lời dự đoán, không cấm tên kỹ năng. Màn đánh dấu tên bằng `data-skill-name`, view có `name`/`suffix`; test quét chữ trừ tên kỹ năng, kèm ca `time_management`.
2. API AC5: đúng các khóa của `data`, `levels[]`, `steps[]`, `skills[]`, `skill`, Stat; từ cấm tiếng Việt trên mọi chuỗi của `data` (trừ `skill.name`) và `meta.coverage_notes[].text`.
3. RED trung thực (mục "RED" ở trên, và "RED dựng lại" dưới đây).
4. US2 scenario 6: một test gieo Postgres đúng số của bản giả (`backend` và `data_engineer`), so `data` thật với `data` giả.
5. `LADDER_LEVELS` của web so với `ladder_levels()` của cấu hình (đọc file TS), kèm chú thích ở file TS.
6. Cấp lạ trong `seniority_mix`: bỏ và ghi cảnh báo thay vì ValueError (500 cho cả vai trò).
7. Liên kết hồ sơ kỹ năng: xem "Kết quả kiểm" dưới đây; không cần sửa.

### RED (2026-12-08, chạy thật)

Test viết trước rồi chạy với code cũ:
- Cấp lạ (6): `tests/api/test_gh118_level_ladder_builder.py` và `test_gh118_level_ladder_stat.py` chạy trên `haido_test`: **2 failed, 34 passed**. Builder: `ValueError: seniority_mix của vai trò backend có cấp ngoài thang: ['principal']`; stat: route trả 500 thay vì 200.
- AC5 web (1): `npx vitest run tests/gh118-level-ladder-view.test.ts tests/gh118-level-ladder-screen.test.tsx`: **2 failed, 25 passed**. Hai ca mới "Quản lý thời gian" đỏ vì view chưa có `name`/`suffix` và màn chưa có `data-skill-name`; hai ca AC5 cũ đã sửa sang "trừ tên kỹ năng" vẫn xanh vì fixture thật không có tên kỹ năng chứa từ cấm (không thể đỏ mà không có ca `time_management`).
- Khóa response và từ cấm API (2), thật = giả (4), `LADDER_LEVELS` (5): **xanh ngay lần chạy đầu** (`test_gh118_level_ladder.py`: 17 passed; `test_gh118_level_ladder_stat.py`: 18 passed), vì chỉ siết kiểm tra trên code đã đúng, không có hành vi mới. Không ghi RED cho chúng.

### RED dựng lại cho backend (không dùng cây làm việc)

Cách làm: `git archive origin/main haido_api | tar -x` vào thư mục tạm ngoài repo (`.../scratchpad/a9-red/`), chép vào đó `tests`, `haido_core`, `config`, `tools`, `scraper` (không có `.venv`), `docs`, `pyproject.toml`, `alembic.ini`, rồi chạy từ thư mục tạm bằng Python của venv của cây làm việc với `-P` (không thêm cwd vào `sys.path` sớm hơn): `python -P -m pytest -q --continue-on-collection-errors tests/api/test_gh118_level_ladder_builder.py tests/api/test_gh118_level_ladder.py tests/api/test_gh118_level_ladder_stat.py tests/tools/test_gh118_ad7.py tests/api/test_ad17_ordinal_allowlist.py tests/api/test_ad17_routes.py tests/api/test_ad17_meta_nguon_stat.py tests/api/test_ad17_web_fixtures.py` (có `HAIDO_TEST_DATABASE_URL`). `haido_api` được import từ thư mục tạm (đã kiểm `haido_api.__file__`), nên là code của `origin/main` hoàn toàn (không có `level_ladder`, schema, route, fixture), còn test là test hiện tại. Trong thư mục tạm không có `HEAD` đã sửa của `tests/api/test_ad17_*`: dùng bản của cây làm việc.

Kết quả: **43 failed, 170 passed, 1 error (collection)**:
- `test_gh118_level_ladder_builder.py`: 1 error, `ModuleNotFoundError: haido_api.level_ladder` (19 test chưa chạy).
- `test_gh118_level_ladder.py` 15 failed và `test_gh118_level_ladder_stat.py` 17 failed: route `/api/v1/level-ladder` chưa có (404 `not_found` thay vì 200, 422, `unknown_cell` hoặc 500) và `KeyError: 'level_ladder'` ở `FakeMarket`.
- `tests/tools/test_gh118_ad7.py` 3 failed; `test_ad17_routes.py` 3 failed; `test_ad17_meta_nguon_stat.py` 2 failed; `test_ad17_web_fixtures.py` 2 failed; `test_ad17_ordinal_allowlist.py` 1 failed.

Không dựng lại được: RED của web (cây làm việc) vẫn chỉ là lỗi "module không resolve" đã ghi ở mục "RED (web)"; đó không chứng minh hành vi nào. Hành vi web chỉ được chứng minh bởi GREEN và bởi hai ca RED thật của đợt này (tên kỹ năng).

### Kết quả kiểm: liên kết ở hồ sơ kỹ năng (7)

`role` ở `skill-profile-screen.tsx` chỉ đến từ: `initialRole` (trang đã loại `all` và mã lạ), `savedRole` (lọc bằng `ROLE_CODES` không có `all`), `chooseRole` (cũng lọc bằng `ROLE_CODES`), hoặc `trial.role` (phiên thử nghiệm; ô chọn không có `all`; có thể bị sửa tay trong sessionStorage nhưng khi đó cả liên kết cặp kỹ năng và liên kết thang cùng trỏ tới trang tự báo "Không có vai trò này" mà không gọi API). Không cần chặn thêm; không đổi code.

### GREEN (2026-12-08)

- Hai file python mới và sửa của đợt này: `test_gh118_level_ladder.py` 17 passed, `test_gh118_level_ladder_stat.py` 18 passed, `test_gh118_level_ladder_builder.py` 19 passed.
- `tests/api`: **1609 passed**. `tests/steps tests/db tests/tools tests/domain`: **1180 passed** (571 s). Phần còn lại (bỏ năm thư mục): **464 passed**.
- Web: `npx vitest run`: **766 passed** (60 file); `npx tsc --noEmit` sạch; `npm run lint` sạch; `npm run build` ra route `/bac-thang-cap-bac`; `web/tsconfig.tsbuildinfo` không đổi.
- `uv run ruff check haido_api haido_core tests`: All checks passed. `tools/gates/check_gates.py`: 10 gates, 10 pass. `docs/api/openapi.json` không đổi (không đổi schema hay docstring route).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: AC4 (lương theo cấp) làm ở backend theo DEC-10 #136. Test của #118 đổi: `test_gh118_level_ladder.py` (test AC4 "không có lương" thành "không có trường dự đoán", tập khóa `levels[]` thêm `pay`, `n_by_measure` thêm `salary`), `test_gh118_level_ladder_builder.py` và `test_gh118_level_ladder_stat.py` (`n_by_measure` có `salary`; so bản giả với bản thật gieo thêm phân bố lương), `tests/tools/test_gh118_ad7.py` (`_ladder_salary` vào đường đọc, thêm một test), `tests/api/test_ad17_ordinal_allowlist.py` (`LadderPay.n_stated`). RED và GREEN của đợt này nằm ở `specs/191-luong-theo-cap/tdd.md` (RED nhóm API: 37 failed, 51 passed; các test mới `test_gh191_level_pay*.py` ở đó). Các đợt cũ giữ nguyên, không xóa. Fixture `level-ladder-*.json` sinh lại từ API giả (có `pay`).

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).

## Đợt 2026-12-10 (#132, DEC-6): câu dẫn không có chữ số

Lý do: DEC-6 (#132) đòi màn của #110, #114, #117, #118 có test bảo đảm câu không chứa chữ số ngoài ô số; #117 và #118 chưa có test này.

Lệnh: `cd web && npx vitest run tests/gh117-skill-pairs-screen.test.tsx tests/gh118-level-ladder-screen.test.tsx -t dec6`

Hành vi: mọi `h1`, `h2`, `h3`, `p` ngoài ô số (bảng, `data-number-cell`, khung "Nguồn và lưu ý", dòng "Chưa đủ dữ liệu (X/30)"), kể cả câu trong danh sách (vd. "Không có kỹ năng nào tăng tỷ lệ ở bước này."), không có chữ số, ở ca đủ mẫu và ca chưa đủ mẫu. Hàm kiểm chung: `web/tests/helpers/dec6.ts` (`sentencesWithDigits`).

RED (chạy thật): 2 failed. Câu dẫn nhúng số tin: "Trong 52 tin entry-level (Intern, Fresher, Junior) của Backend" (#117) và "Số tin theo cấp bậc, toàn quốc, trong 157 tin của vai trò" (#118).

Sửa: câu dẫn bỏ số ("Trong các tin entry-level (Intern, Fresher, Junior) của Backend", "Số tin theo cấp bậc của vai trò, toàn quốc"); số tin sang ô số riêng `nText` "Tính trên <n> tin" (`data-number-cell`, cùng kiểu với `nText` của lộ trình học #121; dòng số của từng cặp ở #117 cũng gắn `data-number-cell`). Số vẫn là `data.n` / `data.n_total` của API (AD-22). Sửa test cũ in câu dẫn cũ: `gh117-skill-pairs-screen`, `gh117-skill-pairs-view`, `gh118-level-ladder-screen`, `gh118-level-ladder-view`.

Review (1 Sonnet): thu hẹp miễn trừ của helper (bỏ `ol`/`ul`, khung nguồn nhận theo tiêu đề "Nguồn và lưu ý"), thêm kiểm câu ở ca bước rỗng của #118, chữ ô số đổi sang `text-text-secondary` cho đủ tương phản.

GREEN: hai test dec6 qua; toàn bộ web `npx vitest run` 67 file, 861 passed; `tsc --noEmit`, `lint`, `build` sạch.
