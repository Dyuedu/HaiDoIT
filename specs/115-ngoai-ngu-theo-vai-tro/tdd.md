# TDD: Ngoại ngữ theo vai trò (#115)

## Lệnh test

```bash
export HAIDO_TEST_DATABASE_URL=postgresql+psycopg://<user>:<mật khẩu>@127.0.0.1:5433/haido_test
uv run pytest tests/domain/test_gh115_languages.py tests/domain/test_gh115_language_aggregate.py \
  tests/api/test_gh115_language_shares.py tests/api/test_gh115_language_shares_stat.py \
  tests/db/test_gh115_language_columns.py tests/steps/test_gh115_language_steps.py \
  tests/tools/test_gh115_ad7_ad11.py -q
cd web && npx vitest run tests/gh178-language-shares-view.test.ts tests/gh178-language-shares-screen.test.tsx
```

## Danh sách hành vi

1. Bộ câu có nhãn (38 ca đầu, nay 72 test gồm ca đợt review; tiếng Anh và tiếng Việt): bắt buộc, điểm cộng, không nhắc, phủ định, tiêu đề điểm cộng, ngữ cảnh thị trường/quốc tịch không tính, "Japanese" trơn cần cue, câu dính liền không lây điểm cộng sang câu trước.
2. Tin nhắc cả bắt buộc và điểm cộng thì bắt buộc thắng; tin điểm cộng nằm ở điểm cộng.
3. `ingest` lưu `languages` (NULL khi tin không có văn bản); kho không chứa văn bản JD (AD-11).
4. `aggregate` đếm theo cụm (mức cao nhất của cụm), chỉ ô entry toàn quốc; `n_scanned` không vượt `n` của ô.
5. Chia phần trăm xác định (Hamilton), ba tỷ trọng cộng đúng 1.0 với mọi bộ đếm.
6. API: đủ mẫu trả ba mức cho từng ngôn ngữ; dưới 30 trả `not_enough_data` kèm `n`, không tỷ trọng; đúng 30 đủ mẫu; mọi phần trăm là `Stat` cùng ô (AD-17); chỉ đọc `stat_*` (AD-7).
7. Migration 0012: cột, bảng, CHECK, hạ cấp; head duy nhất.
8. Web: mục "Ngoại ngữ" thanh ba phần và bảng cùng số, n và ngày snapshot; "Chưa đủ dữ liệu (X/30)"; không phép tính (AD-22); `min-h-target`, tên truy cập, không cuộn ngang ở 360 px.

## RED (2026-12-07)

Chạy thật, code chưa có (số liệu ghi từ các lần chạy trong phiên; không có lần nào được ghi mà chưa chạy).

- Python, ba file test miền, API và aggregate: **lỗi collection** (chưa có `haido_core.domain.languages`, `language_shares`, `LanguageSharesData`), `3 errors`.
- `tests/tools/test_gh115_ad7_ad11.py`, `tests/db/test_gh115_language_columns.py`, `tests/steps/test_gh115_language_steps.py`, `tests/api/test_gh115_language_shares_stat.py` (Postgres không có nên phần DB bị bỏ qua): **4 failed, 1 passed, 19 skipped**.
- Sau khi có module, các test API/aggregate/tools: **2 failed, 21 passed** (đỏ vì route và cột chưa nối vào mọi nơi liệt kê).
- Suite cũ sau khi thêm kind và route: **7 failed, 1093 passed, 216 skipped** (các assert danh sách route, REAL set, Ordinal allowlist, `config_version`, kind hiển thị).
- Web: **11 failed | 1 passed (12)** và **1 failed | 20 passed (21)** (chưa có `language-shares*.ts` và mục trên màn).

## GREEN (2026-12-07)

- `tests/domain/test_gh115_languages.py`: **44 passed** (38 ca có nhãn và 6 ca phụ, gồm câu dính liền).
- Suite python không tính API: **1323 passed, 236 skipped**; `tests/api`: **1093 passed, 216 skipped**. Số skipped là test cần Postgres (xem dưới).
- `ruff check .`: All checks passed. `uv run alembic heads`: một head `0012_haido_language_shares`.
- `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24`: 10 gate pass.
- Web: `npx vitest run` **51 files, 667 passed**; `npx tsc --noEmit` sạch; `npm run lint` sạch; `npm run build` thành công.

Đợt đầu chưa chạy được test cần Postgres (Docker tắt). Đợt review 2026-12-07 đã chạy với Postgres thật; xem đợt review bên dưới.

## Kiểm độ chính xác trên tin thật

Mẫu 50 tin lấy xác định theo băm `job_url` từ `scraper/data/raw/2026-11-05/topdev.jsonl` và `vietnamworks.jsonl`. **Nhãn là cách đọc của chính người viết (Claude), không phải người gán nhãn độc lập**, nên con số này chỉ cho thấy luật khớp với cách đọc đó, không phải độ chính xác thật. Không chép văn bản JD vào repo.

- Cả tin (cả hai ngôn ngữ đúng): **47 / 50**. Theo ô (50 tin x 2 ngôn ngữ): **96 / 100**.
- Trước khi thêm `cued_terms` ("Japanese" trơn cần cue; ca "Japanese omotenashi"): 46 / 50.
- Mẫu chỉ có 2 tin điểm cộng trong nhãn, nên độ chính xác của mức điểm cộng gần như chưa đo. Rà thêm 132 tin ứng viên ngoài mẫu: 5 tin phân loại điểm cộng nằm ngoài mẫu đầu; tin "Project Manager" ("Japanese or English is a plus, but not required") đúng là điểm cộng cho cả hai.
- Ba bất đồng (số thứ tự trong mẫu; nhãn của tôi, luật):
  - #15: tôi `bắt buộc` tiếng Anh, luật `không nhắc`. Dòng "Working English (reading and writing)" nằm ngoài `requirement_text` (bộ lọc mục bỏ dòng này), luật không thấy.
  - #33: tôi `bắt buộc` tiếng Anh, luật `không nhắc`. Dòng "Tiếng Anh: có thể đọc hiểu văn bản và viết" cũng nằm ngoài `requirement_text`.
  - #46: tôi `điểm cộng` cho cả hai, luật `không nhắc`. Dòng "Biết ngoại ngữ (Tiếng Anh, Tiếng Nhật) là một lợi thế" nằm ngoài `requirement_text`.
  - Cả ba là bỏ sót do bộ lọc mục, không phải nhận nhầm mức. Chưa chỉnh bộ lọc mục vì nó dùng chung với kỹ năng (#101) và đổi nó là đổi số liệu kỹ năng; ghi lại như một giới hạn đã biết (luật hơi thiên về bỏ sót, tỷ trọng "không nhắc" có thể cao hơn thực tế).

## Đợt review 2026-12-07 (review fixes)

Lệnh: như mục "Lệnh test" ở trên, với `HAIDO_TEST_DATABASE_URL` trỏ tới `haido_test` (container `haido-local-postgres-1`, cổng 5433), `PYTHONUTF8=1`. Test DB chạy thật, không có skip.

### RED (chạy thật, trước khi sửa code)

- `tests/domain/test_gh115_languages.py` sau khi thêm 26 ca (tiêu chí 1 đến 7 của review): **19 failed, 51 passed**. Đỏ vì luật cũ: tiêu đề mở đầu bằng chữ điểm cộng làm lan điểm cộng, thiếu phủ định tiếng Anh, không tách "nhưng/but/however", điểm cộng lan qua dấu chấm phẩy, chữ điểm cộng trong ngoặc cạnh N1, tiêu đề không đặt lại, N1 đến N5 tính với chữ "cấp".
- API: lần chạy đầu có Postgres, `test_gh115_language_shares*.py`: **4 failed, 17 passed**. Ba đỏ vì chưa có `n_entry` (bản giả, bản thật, ngày snapshot cũ); một đỏ là lỗi dữ liệu của test cũ chưa từng chạy: `_seed_backend(scanned=20)` ghi 10 + 12 > 20, vi phạm CHECK `ck_stat_language_shares_scanned`. Đã sửa dữ liệu test (hàng dưới 22 tin dùng 5 + 6), còn **3 failed**.
- Web: `gh178-language-shares-view.test.ts` và `gh178-language-shares-screen.test.tsx` thêm test cho `readText`, `language-read`, ngày snapshot và tiêu điểm Thử lại: **5 failed, 22 passed**. Test "ngày trên mục là ngày của response ngoại ngữ" đã xanh sẵn (màn đã in `meta.snapshot_date`), được thêm làm test chặn hồi quy.
- Test ngoài nhóm: `test_ad17_ordinal_allowlist.py` (thêm `LanguageSharesData.n_entry`) và `test_ad4_snapshot_schema.py` (cột `languages` của `job_posting_facts`, lần chạy toàn bộ cuối ra **1 failed**; test này trước đó bị bỏ qua vì không có Postgres) sửa assert theo code.

### GREEN

- `tests/domain/test_gh115_languages.py`: **72 passed**.
- `uv run pytest tests/api -q`: **1312 passed, 0 skipped**.
- `uv run pytest --ignore=tests/api -q -rs`: **1586 passed, 1 failed** (`test_ad4_snapshot_schema`, xem trên); sửa assert rồi chạy lại file đó: **8 passed**. Không có test bị bỏ qua, không có dòng "HAIDO_TEST_DATABASE_URL chưa đặt".
- `alembic heads`: một head `0012_haido_language_shares`. `ruff check .`: All checks passed. Gate (10): 10 pass.
- Web: `npx vitest run` **51 files, 673 passed**; `npx tsc --noEmit` sạch; `npm run lint` sạch; `npm run build` thành công.

### Kiểm thử đột biến

Lệnh: tạm sửa một nhánh của `haido_core/domain/languages.py` rồi chạy `uv run pytest tests/domain/test_gh115_languages.py -q`, khôi phục file sau mỗi lần.

| Đột biến | Kết quả |
|---|---|
| điểm cộng đè bắt buộc (`PLUS` thay cho "giữ mức cũ") | 1 failed, 69 passed |
| bỏ che chữ điểm cộng trong ngoặc | 3 failed, 67 passed |
| điểm cộng lan qua dấu chấm phẩy | lần đầu **70 passed (sống sót)**; thêm ca "Ưu tiên tiếng Nhật; tiếng Anh tốt" rồi 1 failed, 71 passed |
| dòng có tên ngôn ngữ vẫn là tiêu đề | lần đầu **sống sót** (ca thử 4 chữ vượt giới hạn 3 chữ); đổi sang ca "Ưu tiên IELTS" rồi 1 failed, 71 passed |
| bỏ khôi phục lượt nhắc sau "nhưng" | 1 failed, 69 passed |

Hai ca thêm sau đột biến (hai hàng cuối) nên 72 test.

### Độ phủ mức điểm cộng trên tin thật (đợt review)

Từ `scraper/data/raw/2026-11-05/topdev.jsonl` và `vietnamworks.jsonl` (ngoài repo): chọn xác định theo băm SHA-1 của `job_url`, các tin có chữ điểm cộng trong 80 ký tự quanh chữ ngôn ngữ (trên văn bản đầy đủ). Chỉ có **24** tin thỏa (dưới 25). **Nhãn là cách đọc của chính tôi (Claude), không phải người gán nhãn độc lập**; chưa chép chữ nào của JD vào repo.

- Luật đọc trên `requirement_text` như `ingest`. Theo ô (24 tin x 2 ngôn ngữ = 48): đồng ý **45 / 48**.
- Nhãn điểm cộng của tôi: 8 ô (tiếng Anh ở 6 tin, tiếng Nhật ở 2 tin). Luật cho điểm cộng ở 7 ô: đúng 6, sai 1.
- **Độ chính xác điểm cộng 6/7 = 85,7%; độ phủ 6/8 = 75,0%.** Mẫu nhỏ, nhãn tự gán: chỉ để tham khảo.
- Hai ô sót (cùng một tin) và một ô nhận nhầm:
  - Tin có dòng "Biết ngoại ngữ (Tiếng Anh, Tiếng Nhật) là một lợi thế" nằm ở mục quyền lợi: bộ lọc mục (`requirement_text`, dùng chung với kỹ năng #101) bỏ cả dòng, luật thấy "không nhắc" cho cả hai ngôn ngữ. Giống ca #46 của mẫu đầu. Không sửa: đổi bộ lọc mục là đổi số kỹ năng.
  - Tin "Tiếng Anh tốt là lợi thế, yêu cầu tối thiểu có thể đọc được tài liệu...": tôi gán bắt buộc (mức tối thiểu là yêu cầu), luật cho điểm cộng vì mệnh đề sau không nhắc ngôn ngữ. Nhập nhằng; không có luật chung rõ ràng nên không sửa.
- Các lỗi khác của mẫu đầu (#15, #33: dòng ngoại ngữ nằm ngoài `requirement_text`) vẫn là giới hạn của bộ lọc mục.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`envelope-meta`, `fake_market.py`, `openapi.json`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/db/snapshot_store.py` (ghi `stat_skill_pairs` trong `replace_stats`); `haido_core/db/tables.py` (thêm bảng `stat_skill_pairs`); `haido_core/domain/display_policy.py` (thêm loại `pair_share`); `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ có mẫu `skill_count`); `haido_core/steps/aggregate.py` (gọi `aggregate_skill_pairs` và ghi `stat_skill_pairs`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu); `tests/api/test_ad17_ordinal_allowlist.py` (thêm `SkillPair.count`, `SkillPairsData.n`, `SkillPairsData.n_entry` vào danh sách Ordinal); `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`); `tests/db/test_ad4_snapshot_schema.py` (thêm `stat_skill_pairs` vào tập bảng mong đợi); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_years.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh115_language_columns.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh164_work_model_columns.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh283_facts_labels.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh285_fact_city.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/domain/test_ad17_display_policy.py` (thêm `pair_share` vào bảng dưới ngưỡng)). Hành vi và AC của issue này không đổi. RED: bản test cũ (assert head Alembic `0016_merge_user_data_language`) chạy trên code có migration 0017: đỏ vì head là `0017_haido_skill_pairs`, đo ngày 2026-12-08 (8 test head của issue này hoặc dùng chung, xem `specs/117-ky-nang-di-cung/tdd.md`); không test nào đỏ vì hành vi của issue này đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).


## Đợt 2026-12-08 (#117, web)

Lý do sửa: #117 sửa file web mà issue này từng đụng: `web/lib/city-shares.ts` (thêm `"pair_share"` vào `MeasureKind` (chỉ thêm)); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi, nên không có RED riêng; GREEN: `cd web && npx vitest run` xanh (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).


## Đợt 2026-12-08 (#117, fixture web)

Lý do sửa: #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Hành vi và AC của issue này không đổi; các ca cũ của file vẫn xanh (`uv run pytest -q tests/api/test_ad17_web_fixtures.py`: 53 passed). RED của bốn ca mới: 4 failed khi chưa có file fixture khớp (ghi ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp); `tests/api/test_ad17_ordinal_allowlist.py` (thêm `LadderLevel.count`, `LadderLevel.n_scanned`, `LevelLadderData.n_total`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json`, `haido_api/schemas/market.py` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tests/api/test_ad17_ordinal_allowlist.py`, `web/tests/fixtures/posting-check-backend.junior.json` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/db/tables.py` (thêm bảng `stat_posting_distributions`); `haido_core/db/snapshot_store.py` (`replace_stats` nhận thêm `posting_distributions` (xóa, kiểm tổng, ghi cùng transaction)); `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô); `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)); `tests/db/test_ad4_snapshot_schema.py` (thêm bảng vào danh sách); `tests/db/test_dat20_stat_tables.py` (head Alembic 0017 → 0018); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_years.py` (head Alembic 0017 → 0018); `tests/db/test_gh115_language_columns.py` (head Alembic 0017 → 0018); `tests/db/test_gh164_work_model_columns.py` (head Alembic 0017 → 0018); `tests/db/test_gh283_facts_labels.py` (head Alembic 0017 → 0018); `tests/db/test_gh285_fact_city.py` (head Alembic 0017 → 0018). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/config.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/envelope.py`, `haido_core/domain/population.py`, `haido_core/steps/aggregate.py`, `haido_core/steps/ingest.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).

Đợt 2026-12-10 (#340, #348): từ vựng đổi phiên bản (`seed-2026-12-10`, 273 mã; `skills_excluded.json` 420 dòng; fixture `skills.json` và `posting-read-*.json` sinh lại); hành vi của issue này không đổi. Xem `specs/340-lanh-dao-khong-phai-ban-lanh-dao/` và `specs/348-ma-ky-nang-sau-278/`.
