# TDD: Chức danh gõ vào thành một vai trò

Theo `docs/templates/test-driven-tdd/test-driven-development.md`.

Lệnh:

```text
uv run pytest tests/api/test_fr18_role_for_title.py -q
cd web && npx vitest run tests/fr18-role-for-title.test.tsx
```

## Các hành vi

1. "Java Backend Developer", "Lập trình viên Java" → `matched`, `backend`; "Tester" → `qa`; "Machine learning engineer" → `ai_ml`.
2. "Kế toán", "Nhân viên bán hàng" → `not_it`, `role = null`.
3. "Developer", "Kỹ sư phần mềm" → `generic`, `role = null`.
4. Chức danh rỗng, toàn khoảng trắng, 121 ký tự, thiếu tham số → 422 `invalid_query`.
5. Response không có số; route nằm trong `NUMBERLESS_ROUTES`.
6. Màn: gõ chức danh khớp → ghi "Backend", ô Vai trò là Backend, tải `skill-rates?role=backend`.
7. Màn: đổi ô Vai trò → tải số của vai trò mới.
8. Màn: `not_it`/`generic` → câu báo không khớp, danh sách vai trò bấm được, không chữ số nào trong vùng kết quả.
9. Màn: ô trống thì bấm tìm không gọi API.

## RED API (2026-11-16)

`uv run pytest tests/api/test_fr18_role_for_title.py -q` → 15 failed: mọi test nhận 404 `not_found` ("Không có đường dẫn này"), vì route `/api/v1/role-for-title` chưa có.

## GREEN API (2026-11-16)

- Thêm `haido_api/schemas/roles.py`, `haido_api/routes/roles.py`, `include_router` trong `haido_api/main.py`.
- `test_ad17_moi_route_tra_envelope` gọi route không số mà không có tham số; thêm `NUMBERLESS_SAMPLE` (truy vấn mẫu của từng route không số) trong `tests/api/test_ad17_routes.py`. Test Ordinal quét thêm `roles.router`.
- `uv run pytest tests/api/test_fr18_role_for_title.py -q` → 15 passed; `uv run pytest tests/api -q` → 379 passed, 74 skipped; `tools/gates/check_gates.py` → 8 pass, 2 skip, 0 fail.

## RED web (2026-11-16)

Lệnh chạy cả sáu file test mới của màn (từ ổ `D:\` viết hoa: chạy từ `/d/...` của Git Bash làm Vitest nạp hai bản `vitest` và mọi file, kể cả test cũ, báo "failed to find the current suite"; đó không phải RED):

```text
cd web && npx vitest run tests/fr19-skill-profile.test.tsx tests/fr18-role-for-title.test.tsx tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx tests/fr14-luu-tick-trinh-duyet.test.tsx tests/fr13-tim-ky-nang-song-ngu.test.tsx tests/fr18-fr19-us-a2-ac.test.tsx
```

- `fr19-skill-profile`, `fr18-role-for-title`, `fr22-mo-lo-trinh-tu-ky-nang`, `fr13-tim-ky-nang-song-ngu`: không nạp được, `Failed to resolve import` `@/lib/skill-rates`, `@/lib/role-for-title`, `@/lib/skill-profile-view`, `@/lib/vocab` (chưa có).
- `fr14-luu-tick-trinh-duyet`: 6/6 failed, `Unable to find role="list" and name /Kỹ năng theo tỷ lệ tin yêu cầu/` (trang vẫn là trang giữ chỗ của #147).
- `fr18-fr19-us-a2-ac`: 7/8 failed cùng lý do; test khóa tên xanh sẵn.

## GREEN web (2026-11-16)

- Lượt đầu sau khi viết màn: 58 passed, 2 failed (`fr13`): ô tìm kỹ năng bị `disabled` tới khi danh sách kỹ năng về, chữ gõ sớm bị mất. Đây là lỗi thật của màn: bỏ `disabled`, kết quả hiện khi danh sách về. Không sửa test.
- `npm run lint` chặn `setState` đồng bộ trong effect khi đọc hồ sơ. Đổi sang `useSyncExternalStore` với `web/lib/profile-store.ts` (server và lần hydrate đầu dùng hồ sơ rỗng).
- Cổng AD-23 chặn `localStorage.getItem/setItem` trong file test; test gieo và đọc hồ sơ bằng `writeProfile`/`readProfile` của `haido-keys.ts`.
- `npx vitest run` → 21 files, 281 passed; `npx tsc --noEmit`, `npm run lint` sạch; `npm run build` xong (`/ho-so-ky-nang`, `/co-van` động).
- `uv run pytest -q` → 1018 passed, 217 skipped; `tools/gates/check_gates.py` → 8 pass, 2 skip, 0 fail.
- Chrome headless trên `next start` với API local (nguồn giả), `/ho-so-ky-nang?role=backend&level=entry`:
  - 360×640: không cuộn ngang (360/360), 15 dòng, không ô bấm nào thấp hơn 44px.
  - 1280×900: không cuộn ngang, không ô bấm nào thấp hơn 44px.
  - Tick Java rồi tải lại: Java vẫn tick, dòng đếm "1/6 kỹ năng cốt lõi bạn đã có" (số của API).
  - Chạm Spring Boot: `/co-van?role=backend&level=entry&skill=spring_boot`, tiêu đề "Lộ trình học: Backend".
  - Chức danh "Lập trình viên Java" qua phép 6 thật: "Hải Đồ dùng vai trò Backend cho chức danh này.", URL `?role=backend&level=entry`.

## Đợt 2026-11-16 (CI của PR #304): thứ tự import

Lý do: job `Python - ruff and pytest` đỏ ở `ruff check` (I001, thứ tự import của `haido_api/routes/roles.py`); lượt kiểm ở máy trước đó không chạy ruff. Không đổi hành vi.

- RED: `uv run ruff check .` → 1 error (I001, `haido_api/routes/roles.py`).
- GREEN: `uv run ruff check --fix` rồi `uv run ruff check .` → All checks passed; `uv run pytest tests/api -q` → 385 passed, 74 skipped; `tools/gates/check_gates.py` → 8 pass, 2 skip, 0 fail.

## Đợt 2026-11-17 (#166): file dùng chung đổi, hành vi của issue này không đổi

Lý do: #166 (hình response `skill-roles`) sửa file mà issue này từng đụng: `haido_api/fake_market.py`, `market_source.py`, `routes/market.py`, `schemas/market.py`, `fixtures/fake_market.json`, `docs/api/*`, `tests/api/test_ad17_routes.py`. Thay đổi: thêm phép `skill_roles`; `role-for-title` không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #166 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `t166_test`) → 1510 passed, không skip; `cd web && npx vitest run` → 22 files, 293 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-11-17 (#151, #106, #103): file dùng chung đổi, AC của issue này không đổi

Lý do: tỷ lệ kỹ năng thật (#151), phép 2 `select_cell` (#106) và ràng buộc lớp đọc (#103) sửa file mà issue này từng đụng:

  - `docs/api/envelope-meta.md` (mô tả bản thật của `skill-rates`);

Hành vi và AC của issue này không đổi: thay đổi chỉ thêm (phương thức `skill_rates` thật, trường `order` có mặc định, một biến môi trường ở prod, một đoạn tài liệu); `city_shares`, `newcomer_roles`, `learning_path`, `skill_roles` của `StatMarket` giữ nguyên. Chi tiết: `specs/151-ty-le-ky-nang-that/plan.md`.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #151, #106, #103 nằm ở `specs/151-ty-le-ky-nang-that/tdd.md`, `specs/106-chon-o-quay-ve/tdd.md`, `specs/103-api-doc-ty-le-that/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx151_test`, không skip) → 1580 passed; `cd web && npx vitest run` → 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

Cập nhật sau review (đợt 2, 2026-11-17): trong `StatMarket` chỉ `skill_rates` đổi thêm (404 khi ô không có hàng tỷ lệ, `n_scanned` nhất quán, chữ nhãn); hành vi và AC của issue này vẫn không đổi. RED và GREEN: `specs/151-ty-le-ky-nang-that/tdd.md` đợt 2.

## Đợt #168 (2026-11-17): file dùng chung đổi, AC của issue này không đổi

Lý do: #168 cài `StatMarket.skill_roles` đọc `stat_skill_rates` (số thật cho `skill-roles`), sửa file mà issue này từng đụng: `docs/api/envelope-meta.md`, `haido_api/stat_market.py`.
Hành vi và AC của issue này không đổi; thay đổi chỉ thêm phương thức `skill_roles` thật và chữ mô tả. RED, GREEN và mutation: `specs/168-ky-nang-vai-tro-that/tdd.md`.

## Đợt #102 (2026-11-19): θ có phiên bản, AC của issue này không đổi

Lý do: #102 đóng băng θ (`config/theta.toml`, `theta-1` = 0,3/0,1), thêm `snapshots.theta_version` (migration 0010) và `meta.thresholds.theta_version`, sửa file mà issue này từng đụng: `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fixtures/fake_market.json`, `haido_api/stat_market.py`.
Giá trị θ không đổi nên số, nhóm và hành vi của issue này không đổi; test chỉ thêm `theta_version` vào ngưỡng hoặc đổi head migration mong đợi sang 0010. RED, GREEN và đột biến: `specs/102-dong-bang-theta/tdd.md`.

## Đợt #327, #328 (2026-11-19): thêm route toàn cảnh thị trường, AC của issue này không đổi

Lý do: #327 và #328 thêm `GET /api/v1/market-overview` và sửa file mà issue này từng đụng (`haido_api/schemas/market.py`, `fake_market.py`, `market_source.py`, `routes/market.py`, `stat_market.py`, `fixtures/fake_market.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_routes.py`). Thay đổi chỉ thêm: schema, phương thức, route, một mục fixture, một dòng `SAMPLE_QUERY`; route cũ và số của chúng không đổi.

- RED và GREEN: `specs/327-tong-quan-thi-truong-api/tdd.md`. `uv run pytest -q` → 1336 passed, 304 skipped.

## Đợt #278 (2026-11-23): fixture `skills.json` sinh lại, AC của issue này không đổi

Lý do: commit `fecab28` (#149, #150) tạo `web/tests/fixtures/skills.json`; #278 sinh lại file này từ response `GET /api/v1/skills` vì từ vựng lớn lên 265 mã, `vocab_version` `seed-2026-11-23`. Hình dạng không đổi, hành vi `role-for-title` của issue này không đổi.

- RED: `tests/api/test_ad17_web_fixtures.py::test_ad17_fixture_web_khop_response_skills` đỏ khi từ vựng đã đổi mà fixture chưa sinh lại (chạy thật ở đợt đầu của #278).
- GREEN: sau khi sinh lại, test xanh; `cd web && npx vitest run` xanh. Số liệu đầy đủ: `specs/278-ma-ky-nang-thuong-gap/tdd.md`.

## Đợt #343 (2026-11-23): cache response, AC của issue này không đổi

Lý do: #343 sửa `haido_api/main.py` để thêm middleware cache response cho `GET /api/v1/*`. Request có tham số `title` không bao giờ đi qua cache, nên máy chủ vẫn không giữ chức danh người dùng gõ; response của `role-for-title` không có header `x-cache`.

- RED và GREEN: `specs/343-cache-response/tdd.md` (`test_gh343_khong_cache_du_lieu_nguoi_dung_go`, `test_gh343_khong_giu_ban_sao_nao_cua_chuc_danh`).

## Đợt #217 (2026-11-25): lộ trình học thành chủ đề

Lý do: sửa file mà issue này từng đụng (trong số `fake_market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tools/gates/check_gates.py`, `web/lib/learning-path.ts`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/217-man-lo-trinh/tdd.md` đợt 4.

## Đợt #216 (2026-11-25): lộ trình thật trong StatMarket

Lý do: sửa file mà issue này từng đụng (trong số `stat_market.py`, `check_gates.py`, `envelope-meta.md`, `compose.prod.yml`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/216-lo-trinh-that/tdd.md`.

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/main.py`, `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/stat_market.py`, `tests/api/test_ad17_ordinal_allowlist.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py`.

**Hành vi của issue này**: không đổi; không AC nào của #150 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt 2026-12-01 (#164)

Sửa code dùng chung theo #164 (kiểu làm việc: `job_posting_facts.work_model`, bốn số `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` của `stat_cells`, migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005). Hành vi của issue này không đổi, không AC nào đổi. Test "head duy nhất" và test cột của các file liên quan được cập nhật sang 0011 và cột mới. RED/GREEN của đợt này ở `specs/164-kieu-lam-viec/tdd.md`; toàn bộ test cũ của issue này vẫn xanh trong lần chạy toàn bộ cuối đợt.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/market_source.py`, `haido_api/routes/market.py`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `tests/api/test_ad17_routes.py`, `tests/api/test_ad17_web_fixtures.py`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/classify.toml` (thêm mục `[languages]`, `classify_version` thành `classify-2026-12-07.1`); `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/schemas/market.py` (thêm schema ngoại ngữ); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/domain/classify.py` (`ClassifyConfig` có thêm trường `languages`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/api/test_ad17_ordinal_allowlist.py`; `tests/api/test_ad17_routes.py`; `tests/api/test_ad17_web_fixtures.py`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`envelope-meta`, `fake_market.py`, `openapi.json`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`) | file test: `tests/api/test_ad17_ordinal_allowlist.py` (thêm `SkillPair.count`, `SkillPairsData.n`, `SkillPairsData.n_entry` vào danh sách Ordinal); `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).


## Đợt 2026-12-08 (#117, fixture web)

Lý do sửa: #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Hành vi và AC của issue này không đổi; các ca cũ của file vẫn xanh (`uv run pytest -q tests/api/test_ad17_web_fixtures.py`: 53 passed). RED của bốn ca mới: 4 failed khi chưa có file fixture khớp (ghi ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_ordinal_allowlist.py` (thêm `LadderLevel.count`, `LadderLevel.n_scanned`, `LevelLadderData.n_total`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).

Đợt 2026-12-10 (#340, #348): từ vựng đổi phiên bản (`seed-2026-12-10`, 273 mã; `skills_excluded.json` 420 dòng; fixture `skills.json` và `posting-read-*.json` sinh lại); hành vi của issue này không đổi. Xem `specs/340-lanh-dao-khong-phai-ban-lanh-dao/` và `specs/348-ma-ky-nang-sau-278/`.
