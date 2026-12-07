# Implementation Plan: Ngoại ngữ theo vai trò (#115)

**Input**: `specs/115-ngoai-ngu-theo-vai-tro/spec.md`

## Tóm tắt

`ingest` đọc ngoại ngữ bằng luật (`classify_languages`) rồi lưu `job_posting_facts.languages` (JSONB, NULL được). `aggregate` đếm theo cụm cho ô entry toàn quốc, ghi `stat_language_shares`. API `GET /api/v1/language-shares?role=` đọc bảng này (hoặc dữ liệu giả) và chia phần trăm. Web thêm mục "Ngoại ngữ" vào màn Hồ sơ kỹ năng.

## File code

- Mới: `haido_core/domain/languages.py`, `haido_core/domain/language_shares.py`, `haido_core/db/migrations/versions/0012_haido_language_shares.py`, `haido_api/language_shares.py`, `web/lib/language-shares.ts`, `web/lib/language-shares-view.ts`, `web/app/components/skill-profile/language-shares-section.tsx`.
- Sửa: `config/classify.toml`, `config/rules.toml`, `haido_core/config.py`, `haido_core/domain/classify.py`, `haido_core/domain/population.py`, `haido_core/domain/display_policy.py`, `haido_core/domain/envelope.py`, `haido_core/db/tables.py`, `haido_core/db/snapshot_store.py`, `haido_core/steps/ingest.py`, `haido_core/steps/aggregate.py`, `haido_api/schemas/market.py`, `haido_api/market_source.py`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_api/routes/market.py`, `haido_api/fixtures/fake_market.json`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `web/lib/city-shares.ts`, `web/app/components/skill-profile/skill-profile-screen.tsx`.

## File test

- Mới: `tests/domain/test_gh115_languages.py`, `tests/domain/test_gh115_language_aggregate.py`, `tests/api/test_gh115_language_shares.py`, `tests/api/test_gh115_language_shares_stat.py`, `tests/db/test_gh115_language_columns.py`, `tests/steps/test_gh115_language_steps.py`, `tests/tools/test_gh115_ad7_ad11.py`, `web/tests/gh178-language-shares-view.test.ts`, `web/tests/gh178-language-shares-screen.test.tsx`, `web/tests/fixtures/language-shares-{backend,frontend,mobile}.json`.
- Sửa theo head 0012 và bảng mới: các `tests/db/test_*` có assert head, `test_ad4_snapshot_schema.py`; theo route mới: `tests/api/test_ad17_routes.py`, `test_ad17_meta_nguon_stat.py`, `test_ad17_ordinal_allowlist.py`, `test_ad17_web_fixtures.py`; `tests/domain/test_ad17_display_policy.py`; `tests/core/test_ad10_rules_config.py`; `web/tests/helpers/skill-profile.ts`; bảy `web/tests/fixtures/posting-check-*.json` (`config_version`).

## Đợt review 2026-12-07

- Sửa: `haido_core/domain/languages.py` (tách mệnh đề ở "nhưng/but/however", tiêu đề đặt lại điểm cộng, chữ điểm cộng trong ngoặc cạnh cấp chứng chỉ, N1 đến N5 cần chữ Nhật), `config/classify.toml` (mục `[languages]`: `clause_breaks`, `required_markers`, thêm phủ định và khóa tiêu đề, `max_heading_words = 3`, `level_context`), `haido_core/config.py` (đọc hai khóa mới), `haido_api/schemas/market.py` và `haido_api/language_shares.py` (`n_entry`), `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `web/lib/language-shares.ts`, `web/lib/language-shares-view.ts`, `web/app/components/skill-profile/language-shares-section.tsx`, `web/app/components/skill-profile/skill-profile-screen.tsx` (dòng trạng thái và tiêu điểm Thử lại), ba `web/tests/fixtures/language-shares-*.json`.
- Test sửa: `tests/domain/test_gh115_languages.py`, `tests/api/test_gh115_language_shares.py`, `tests/api/test_gh115_language_shares_stat.py` (hàng mẫu dưới 22 tin vi phạm CHECK `n_required + n_plus <= n_scanned`), `tests/api/test_ad17_ordinal_allowlist.py`, `web/tests/gh178-*`. Đổi tên `test_fr19_*` thành `test_ad17_gh175_*`, `test_ad11_gh176_*`, `test_ad7_gh177_*`, `test_ad22`-gh178 (web).
- `classify_version` giữ `classify-2026-12-07.1`: nhánh này chưa phát hành.

## Rủi ro

- Luật chữ sai ở câu lạ: đo bằng mẫu 50 tin thật (xem `tdd.md`), nhãn do chính người viết đọc, không phải người gán nhãn độc lập.
- `classify_version` tăng nên `ingest` đêm đầu thêm một hàng dữ kiện cho mỗi tin trong cửa sổ 60 ngày (một lần).
- Đã chạy test cần Postgres trong đợt review (xem `tdd.md`).
