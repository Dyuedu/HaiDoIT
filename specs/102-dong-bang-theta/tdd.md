# TDD: Hiệu chỉnh và đóng băng θ_core, θ_common (#102)

**Spec**: `specs/102-dong-bang-theta/spec.md`. **Nhánh**: `gh-102-dong-bang-theta`.

## Lệnh test

```bash
export PYTHONUTF8=1; unset VIRTUAL_ENV
export HAIDO_TEST_DATABASE_URL="postgresql+psycopg://<user>:<pass>@127.0.0.1:5433/haido_test"
uv run pytest -q tests/core/test_gh102_theta_dong_bang.py tests/api/test_gh102_stat_market_theta.py \
  tests/api/test_gh102_theta_version_fake.py tests/db/test_gh102_snapshot_theta_version.py \
  tests/steps/test_gh102_aggregate_theta_version.py tests/tools/test_gh102_calibrate_theta.py
uv run pytest -q                  # toàn bộ
cd web && npx vitest run && npx tsc --noEmit && npx eslint .
```

## Hành vi cần chứng minh

1. Sổ đăng ký `config/theta.toml` được nạp; `rules.theta_version`, `rules.theta(version)` đúng (US1.1).
2. Test ghim `PINNED`: sửa, xóa phiên bản đã ghim, hay thêm phiên bản không ghim thì đỏ (US1.2).
3. Sổ đăng ký sai là `ConfigError` (US1.3).
4. `aggregate` ghi `snapshots.theta_version`; phiên bản hiện hành lạ là `StepError` (US1.4).
5. `StatMarket` nhóm và ghi `meta.thresholds` bằng θ của snapshot, không phải θ hiện hành (US1.5).
6. NULL đọc là `theta-1` (US1.6). Phiên bản lạ là `RuntimeError`, 500 (US1.7).
7. `meta.thresholds.theta_version` ở mọi route, giả và thật (US1.8).
8. Migration 0010: cột text nullable (US1, FR-003).
9. Script `tools/theta/calibrate_theta.py` in bảng `core,common`, chỉ SELECT trên `snapshots`, `stat_skill_rates` và `stat_sources` (US2.2; đợt review 2026-11-19).

## RED (2026-11-19)

Chạy 6 file test mới trên code gốc: worktree tạm từ `origin/main` (d1a48f5), chỉ chép 6 file test sang, không có code của #102.

- Cả 6 file: `4 errors during collection`. `test_gh102_theta_dong_bang.py`, `test_gh102_stat_market_theta.py`,
  `test_gh102_aggregate_theta_version.py` lỗi `ImportError` (chưa có `DEFAULT_THETA_PATH`, `ThetaVersion`);
  `test_gh102_calibrate_theta.py` lỗi `ModuleNotFoundError: tools.theta`.
- Hai file nạp được (`test_gh102_theta_version_fake.py`, `test_gh102_snapshot_theta_version.py`): **11 failed, 2 passed**.
  Fail vì `meta.thresholds` chưa có `theta_version` (5 route giả, fixture), `Thresholds` chưa nhận và chưa bắt buộc
  `theta_version`, bảng `snapshots` chưa có cột `theta_version` (cả DB lẫn `tables.py`). Hai test xanh sẵn là ca `Thresholds`
  từ chối `theta_version` rỗng/sai kiểu, vì `extra="forbid"` đã từ chối khóa lạ từ trước.

## GREEN (2026-11-19)

- 6 file test mới cùng `tests/api/test_fr09_skill_roles_stat.py`: xanh.
- Lượt toàn bộ đầu tiên: 8 failed. 7 là test cũ ghim head migration (0004–0009 "là head duy nhất" mong `0009`, `test_ad4` mong
  cột của `snapshots` không có `theta_version`): sửa sang `0010_haido_snapshot_theta` theo cùng mẫu #101 đã dùng khi nối 0009.
  1 (`test_fr09_dung_nguong_mau_...`) fail vì lượt đó chạy song song với `check_gates.py` trên cùng `haido_test`; chạy riêng 3 lần
  đều xanh.
- Chạy lại toàn bộ, không chạy gì song song: `uv run pytest -q` → **1692 passed**.
- `ruff check .` sạch. `tools/gates/check_gates.py` → 10 pass. `alembic heads` → một head `0010_haido_snapshot_theta`.
- Web: `npx vitest run` → 27 files, 347 passed; `tsc --noEmit` và `eslint .` sạch.

## Đột biến (2026-11-19)

Mỗi đột biến áp tạm vào một file, chạy 6 file test #102, khôi phục và kiểm `git status` không đổi.

| Đột biến | Kết quả |
|---|---|
| M1: sửa `theta-1` thành θ_core 0,35 trong `config/theta.toml` | 14 failed |
| M2: `_thresholds` dùng phiên bản hiện hành thay vì phiên bản của snapshot (đổi cả nhóm kỹ năng lẫn `meta.thresholds`, chỉ một chỗ trong `_thresholds`) | 13 failed |
| M2b: chỉ lời gọi `SkillGrouper` trong `skill_rates` dùng `rules.theta_core`/`rules.theta_common` (`meta` vẫn đúng) | 3 failed (chạy bản đầu của 6 file test; đo lại ở đợt review: 3) |
| M3: `replace_stats` không ghi `snapshots.theta_version` | 4 failed |
| M4: NULL đọc là phiên bản hiện hành thay vì `theta-1` | 1 failed |

## Ghi chú

- Subagent cài đặt dừng giữa chừng vì lỗi tài khoản (HTTP 403) trước khi viết file này. RED ở trên được chạy lại sau đó trên
  code gốc, không chép từ lượt chạy của subagent; lượt chạy toàn bộ dở dang của nó (7 fail ở 85%) không được tính.
- Danh sách issue cũ cần thêm đợt lấy từ dòng tiêu đề commit (`git log --format=%s -- <file>`) và đường dẫn file trong
  `specs/*/plan.md`, `specs/*/tasks.md`. Có `specs/`: #100, #101, #103, #106, #144, #145, #146, #147, #148, #149, #150, #151, #163,
  #166, #168, #205, #212, #280, #283, #284, #285, #296, #302, #309. Không có `specs/`: #2, #6, #46, #93, #113, #140, #162, #259, #263.

## Đợt review (2026-11-19)

Lý do: review chỉ ra các chỗ hở của bản đầu: `replace_stats` ghi `theta_version` vào bất kỳ snapshot nào; script hiệu chỉnh chọn snapshot lỏng hơn API; `rules.toml` còn khóa θ cũ thì bị bỏ qua; NULL đọc là `theta_versions[0]` (phụ thuộc vị trí); bộ đọc `theta.toml` còn lỏng; các test chưa đủ chặt. AC của #102 không đổi.

### Hành vi cần chứng minh thêm

1. `replace_stats` chỉ cập nhật `snapshot_id = S AND status = 'open'`; rowcount khác 1 là `ValueError` ("không có hoặc không còn open") và không đổi `theta_version`; luồng `aggregate` vẫn chạy.
2. Script hiệu chỉnh bỏ snapshot có tỷ lệ nhưng không có `stat_sources` (như `_latest_with_skill_rates`); vai trò có `n_scanned == min_sample` được tính; mọi câu SQL là SELECT và chỉ đụng `snapshots`, `stat_skill_rates`, `stat_sources`.
3. `rules.toml` còn `theta_core`/`theta_common` là `ConfigError` nói θ nay ở `config/theta.toml` và chọn bằng `theta_version`.
4. `PRE_FREEZE_THETA_VERSION = "theta-1"` là hằng của NULL; `load_theta_versions` và `load_rules` từ chối sổ đăng ký không có `theta-1` hoặc có nhưng không đứng đầu; `StatMarket._thresholds` dùng hằng.
5. `_theta_entry`: `id` có khoảng trắng hai đầu bị từ chối (không cắt); `calibrated_on` phải là ngày ISO `YYYY-MM-DD`; khóa lạ trong mục và ở cấp cao nhất bị từ chối; cận dưới của θ (`0.3/-0.1`, `0/-0.0001`) báo thông điệp "từ 0 đến 1"; số nguyên và `core == common` được chấp nhận.
6. NULL đọc là `theta-1` ở cả bốn route số liệu khi hiện hành là `theta-test`; 500 vì phiên bản lạ không có `data`/`meta` và không lộ tên phiên bản.
7. Test tài liệu (AC2): mọi id đã ghim có trong `docs/data/theta.md`; bảng "Phiên bản hiện hành" đánh dấu đúng `rules.theta_version`. Test ghim tách hai: "phiên bản đầu là `PRE_FREEZE_THETA_VERSION`" và "phiên bản hiện hành nằm trong `PINNED`".

### RED

Test viết trước, chạy trên code của bản đầu (chưa sửa code). `tests/core/test_gh102_theta_dong_bang.py` import `PRE_FREEZE_THETA_VERSION` nên lúc đầu chỉ có lỗi thu thập (`ImportError`, 1 error); để thấy từng test, thêm RIÊNG hằng `PRE_FREEZE_THETA_VERSION = "theta-1"` vào `haido_core/config.py` (chưa có kiểm tra nào) rồi chạy lại.

- 5 file còn lại (`tests/api/test_gh102_stat_market_theta.py`, `test_gh102_theta_version_fake.py`, `tests/db/test_gh102_snapshot_theta_version.py`, `tests/steps/test_gh102_aggregate_theta_version.py`, `tests/tools/test_gh102_calibrate_theta.py`): **5 failed, 43 passed**. 3 fail của `replace_stats` (`published`, `partial`, snapshot không tồn tại: "DID NOT RAISE"); 2 fail của script (snapshot mới hơn không có nguồn vẫn bị chọn; câu SQL của script không đụng `stat_sources`).
- `tests/core/test_gh102_theta_dong_bang.py` (sau khi thêm riêng hằng): **18 failed, 37 passed**. 3 id có khoảng trắng, 8 `calibrated_on` sai, 1 khóa lạ trong mục, 1 khóa lạ cấp cao nhất, 1 mục đầu không phải `theta-1`, 1 thiếu `theta-1`, 2 khóa θ cũ trong `rules.toml`, 1 test tài liệu (bảng chưa có cột "Hiện hành").
- Tổng RED có sai số hành vi: **23 failed** (cộng 1 lỗi thu thập ban đầu).

Các test sau đã xanh sẵn trên code cũ, nên RED của chúng được chứng minh bằng đột biến (bảng dưới), không bằng lần chạy này: NULL ở cả bốn route khi hiện hành đổi và 500 chặt hơn (item 6), `n_scanned == min_sample`, cận dưới của θ, các ca chấp nhận (số nguyên, `core == common`), test ghim tách đôi, test tài liệu `PINNED` có trong doc.

### GREEN

- Sau khi sửa code (`snapshot_store.py`, `config.py`, `stat_market.py`, `calibrate_theta.py`) và `docs/data/theta.md`: 6 file test #102 **103 passed**.
- `uv run pytest -q` (một mình): **1730 passed** (550 giây). Lượt trước 1692; 38 test mới.
- `uv run ruff check .`: sạch (`All checks passed!`).
- `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` (một mình): 10 gate: 10 pass, 0 skipped, 0 failed.
- `uv run alembic heads`: một head `0010_haido_snapshot_theta`
- Web: `npx vitest run`: 27 file, 347 passed; `npx tsc --noEmit`: sạch (exit 0); `npx eslint .`: sạch (exit 0).

### Đột biến của đợt review

Mỗi đột biến áp tạm vào một file, chạy 6 file test #102 (103 test), khôi phục byte-for-byte (so bằng `cmp`).

| Đột biến | Mục | Kết quả |
|---|---|---|
| M5: bỏ `status == "open"` khỏi UPDATE trong `replace_stats` | 1 | 2 failed (`published`, `partial`) |
| M6: bỏ `has_sources` khỏi câu chọn snapshot của script | 2 | 2 failed |
| M7: `n_scanned > min_sample` thay `>=` trong script | 2 | 1 failed |
| M8: bỏ kiểm khóa θ cũ trong `load_rules` | 3 | 2 failed |
| M9: NULL đọc là `rules.theta_version` thay vì `PRE_FREEZE_THETA_VERSION` | 4, 6 | 5 failed (bản đầu chỉ 1) |
| M10: bỏ kiểm "mục đầu phải là theta-1" | 4 | 2 failed |
| M11: bỏ cận dưới `0 <=` của θ trong `_theta_entry` | 5 | 4 failed |
| M2 đo lại: `_thresholds` dùng phiên bản hiện hành | cũ | 17 failed (bản đầu 13; thêm test mới) |
| M12 (M2b): chỉ lời gọi `SkillGrouper` dùng θ hiện hành | cũ | 3 failed |

Cả chín đột biến đều bị giết. Ghi chú: M5 cho 2 fail, không phải 3, vì ca "snapshot không tồn tại" vẫn bị rowcount 0 chặn dù không có bộ lọc `status`.

## Đợt #217 (2026-11-25): lộ trình học thành chủ đề

Lý do: sửa file mà issue này từng đụng (trong số `fake_market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tools/gates/check_gates.py`, `web/lib/learning-path.ts`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/217-man-lo-trinh/tdd.md` đợt 4.

## Đợt #216 (2026-11-25): lộ trình thật trong StatMarket

Lý do: sửa file mà issue này từng đụng (trong số `stat_market.py`, `check_gates.py`, `envelope-meta.md`, `compose.prod.yml`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/216-lo-trinh-that/tdd.md`.

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fixtures/fake_market.json`, `haido_api/stat_market.py`, `haido_core/config.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr09_skill_roles_stat.py`, `tests/api/test_fr19_skill_rates_stat.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/api/test_gh102_stat_market_theta.py`, `tests/core/test_ad10_rules_config.py`.

**Hành vi của issue này**: không đổi; không AC nào của #102 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt 2026-12-01 (#164)

Sửa code dùng chung theo #164 (kiểu làm việc: `job_posting_facts.work_model`, bốn số `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` của `stat_cells`, migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005). Hành vi của issue này không đổi, không AC nào đổi. Test "head duy nhất" và test cột của các file liên quan được cập nhật sang 0011 và cột mới. RED/GREEN của đợt này ở `specs/164-kieu-lam-viec/tdd.md`; toàn bộ test cũ của issue này vẫn xanh trong lần chạy toàn bộ cuối đợt.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fixtures/fake_market.json`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`, `tests/api/test_dat20_stat_market.py`, `tests/api/test_fr09_skill_roles_stat.py`, `tests/api/test_fr19_skill_rates_stat.py`, `tests/api/test_fr33_city_shares_level.py`, `tests/api/test_gh102_stat_market_theta.py`, `web/lib/city-shares.ts`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt 2026-12-03 (#180, #181): sửa test chung

Hành vi không đổi, AC vẫn đúng. Sửa `tests/domain/test_ad17_display_policy.py` (thêm kind `work_model_share`).

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/config.py` (đọc mục `[languages]` vào `ClassifyConfig`); `haido_core/db/snapshot_store.py` (ghi và đọc `stat_language_shares`, đọc cột `languages`); `haido_core/db/tables.py` (thêm cột `job_posting_facts.languages` và bảng `stat_language_shares`); `haido_core/domain/envelope.py` (thêm khóa `language_scanned` của `n_by_measure`); `haido_core/steps/aggregate.py` (ghi `stat_language_shares`); `web/lib/city-shares.ts` (thêm `language_share` vào `MeasureKind`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/core/test_ad10_rules_config.py`; `tests/db/test_ad4_snapshot_schema.py`; `tests/db/test_dat20_stat_tables.py`; `tests/db/test_dat29_stat_skill_rates.py`; `tests/db/test_fr33_stat_city_shares_level.py`; `tests/db/test_fr33_stat_years.py`; `tests/db/test_gh283_facts_labels.py`; `tests/db/test_gh285_fact_city.py`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`envelope-meta`, `openapi.json`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/db/snapshot_store.py` (ghi `stat_skill_pairs` trong `replace_stats`); `haido_core/db/tables.py` (thêm bảng `stat_skill_pairs`); `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ có mẫu `skill_count`); `haido_core/steps/aggregate.py` (gọi `aggregate_skill_pairs` và ghi `stat_skill_pairs`) | file test: `tests/db/test_ad4_snapshot_schema.py` (thêm `stat_skill_pairs` vào tập bảng mong đợi); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_years.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh283_facts_labels.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh285_fact_city.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`)). Hành vi và AC của issue này không đổi. RED: bản test cũ (assert head Alembic `0016_merge_user_data_language`) chạy trên code có migration 0017: đỏ vì head là `0017_haido_skill_pairs`, đo ngày 2026-12-08 (6 test head của issue này hoặc dùng chung, xem `specs/117-ky-nang-di-cung/tdd.md`); không test nào đỏ vì hành vi của issue này đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).


## Đợt 2026-12-08 (#117, web)

Lý do sửa: #117 sửa file web mà issue này từng đụng: `web/lib/city-shares.ts` (thêm `"pair_share"` vào `MeasureKind` (chỉ thêm)). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi, nên không có RED riêng; GREEN: `cd web && npx vitest run` xanh (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `web/tests/fixtures/market-overview.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/db/tables.py` (thêm bảng `stat_posting_distributions`); `haido_core/db/snapshot_store.py` (`replace_stats` nhận thêm `posting_distributions` (xóa, kiểm tổng, ghi cùng transaction)); `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô); `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `tests/db/test_ad4_snapshot_schema.py` (thêm bảng vào danh sách); `tests/db/test_dat20_stat_tables.py` (head Alembic 0017 → 0018); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_years.py` (head Alembic 0017 → 0018); `tests/db/test_gh283_facts_labels.py` (head Alembic 0017 → 0018); `tests/db/test_gh285_fact_city.py` (head Alembic 0017 → 0018). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fixtures/fake_market.json`, `haido_api/stat_market.py`, `haido_core/config.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/envelope.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
