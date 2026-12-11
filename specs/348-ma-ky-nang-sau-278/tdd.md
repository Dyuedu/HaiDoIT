# TDD: Mã kỹ năng cho thẻ còn sót sau #278 (#348)

## Lệnh test

```bash
export HAIDO_TEST_DATABASE_URL=postgresql+psycopg://<user>:<mật khẩu>@127.0.0.1:5433/haido_test
uv run pytest tests/domain/test_gh348_vocab.py tests/domain/test_gh340_leadership.py -q
uv run python tools/vocab/skill_gaps.py --after specs/348-ma-ky-nang-sau-278/gaps-2026-12-10.json --min-postings 20
```

Đủ bộ (ba lượt): `uv run pytest tests/api -q`; `uv run pytest tests/steps tests/db tests/tools tests/domain -q`; `uv run pytest tests -q --ignore=tests/api --ignore=tests/steps --ignore=tests/db --ignore=tests/tools --ignore=tests/domain`; `uv run ruff check haido_api haido_core tests tools`; ở `web/`: `npx vitest run`.

## Danh sách hành vi

1. AC1: mỗi trong 1.065 khóa từ 20 tin của `gaps-2026-12-10.json` có trong `lookup`/`composites` hoặc có trong danh sách loại trừ có lý do; 262 dòng loại trừ mới khớp quyết định (lý do, số tin, cách viết) và `gaps`; danh sách có 420 dòng, `snapshot` `2026-12-10`, `version` `excluded-2026-12-10`; khóa loại trừ không là khóa từ vựng.
2. AC2: 326 dòng quyết định: `alias`/`new` tra ra đúng mã đã duyệt, `exclude` không nằm trong `lookup`; tám mã mới có tên Anh, tên Việt đúng quyết định, `source` bắt đầu `gh-348`, tên Anh, tên Việt và khóa thẻ về một mã; `miro`, `balsamiq`, `axure` cùng `wireframing`; không khóa nào thuộc hai mã.
3. AC3: mười khóa `scan_skip` không nằm trong `scan_terms` nhưng còn trong `lookup`; văn bản chỉ có các chữ đó không ra lượt nhắc; tám thẻ mới vẫn được quét ("maven, wordpress, sharepoint, power apps, ...").
4. AC4: `version` là `seed-2026-12-10`; mã của `#278` còn; 273 mã. Tỷ lệ lượt nhắc có mã trước/sau: `--after` (số bên dưới).

## RED (2026-12-10)

Chạy thật, dữ liệu chưa đổi (`seed-2026-11-23`), cùng lượt với test của #340: `uv run pytest tests/domain/test_gh340_leadership.py tests/domain/test_gh348_vocab.py -q` → **25 failed, 7 passed**. Riêng `test_gh348_vocab.py`: **16 failed, 1 passed** (17 test):

| Test | Vì sao đỏ |
|---|---|
| `..._ac1_moi_the_tu_20_tin_co_ma_...` | 484 khóa chưa có mã trong từ vựng: 158 đã nằm trong danh sách loại trừ, 326 chưa có mã và chưa loại trừ |
| `..._ac1_262_the_loai_tru_...` | `skills_excluded.json` chưa có 262 dòng |
| `..._ac2_moi_dong_quyet_dinh_ra_dung_ma_da_duyet` | 56 khóa `alias` và 8 khóa `new` chưa tra ra đúng mã |
| `..._ac2_tam_ma_moi_...` | tám mã chưa có (`KeyError`) |
| `..._ac2_cach_viet_anh_va_viet_...` | `wireframing`, `power apps` chưa có trong `lookup` |
| `..._ac3_the_chung_chung_...` | mười khóa còn trong `scan_terms` (`lanh dao`, `mang`, `make`...) |
| `..._the_moi_van_duoc_quet_trong_jd` | thẻ mới chưa quét được |
| `..._ac4_phien_ban_doi_...` | `version` còn `seed-2026-11-23` |
| `..._ma_moi_co_trong_tu_vung[...]` (8 ca) | mã chưa có |

Test xanh sẵn: `test_gh348_ac2_hai_ma_khong_giu_chung_mot_khoa_sau_khi_bo_dau` (hàng rào cho hành vi cũ).

Lượt chạy đầu sau khi sửa dữ liệu còn một lỗi của chính việc sửa: `skills_seed.json` ném `ValueError: mã phải không trùng và xếp theo thứ tự chữ cái` vì tám mã mới thêm vào cuối; sắp lại theo mã.

## GREEN (2026-12-10)

Thứ tự sửa: `skills_seed.json` (8 mã, 56 bí danh, `scan_skip` +10, `leadership` +6 bí danh, `version`), `skills_excluded.json` (+262 dòng), `web/tests/fixtures`, docs.

- `tests/domain/test_gh348_vocab.py` + `tests/domain/test_gh340_leadership.py`: **32 passed**.
- `uv run python tools/vocab/skill_gaps.py --after specs/348-ma-ky-nang-sau-278/gaps-2026-12-10.json --min-postings 20`: 1.065 khóa; có mã **581 → 645**; loại trừ **420**; chưa có mã chưa loại trừ **0**; lượt nhắc thẻ có mã **46.966 → 48.484** trên 74.669 (**62,9% → 64,9%**). Bảng theo vai trò: cột "trước" lấy từ prod (`docs/data/vocabulary.md`), cột "sau" đo sau deploy.

### Test cũ đổi kỳ vọng vì từ vựng lớn lên

| Test | Issue | Vì sao |
|---|---|---|
| `tests/domain/test_gh278_vocab.py::test_gh278_ac1_the_da_loai_tru_co_ly_do_va_so_tin_bang_chung` | #278 | danh sách loại trừ nay 420 dòng, `snapshot` `2026-12-10`; 158 dòng đầu vẫn kiểm theo `gaps-2026-11-20.json` |
| `tests/domain/test_gh278_vocab.py::test_gh278_40_ma_moi_co_ten_anh_viet_va_nguon` | #278 | số mã 265 thành 273 |
| `tests/api/test_ad17_web_fixtures.py::test_ad17_fixture_web_khop_response_skills`, `..._posting_read[...]` (6 ca) | #207, #230 | `web/tests/fixtures/skills.json` (273 mã, `vocab_version`) và `posting-read-*.json` (chỉ `vocab_version`) sinh lại từ response |

### Kết quả cuối (chạy thật, Postgres local `haido_test`, cổng 5433)

- `uv run pytest tests/api -q` → **1821 passed**.
- `uv run pytest tests/steps tests/db tests/tools tests/domain -q` → **1325 passed**.
- `uv run pytest tests -q --ignore=tests/api --ignore=tests/steps --ignore=tests/db --ignore=tests/tools --ignore=tests/domain` → **533 passed**. Không test nào bị skip.
- `uv run ruff check .` → All checks passed. Gõ đúng `ruff check haido_api haido_core tests tools` ra 119 lỗi có sẵn (UP031, FURB167, BLE001...) ở file không thuộc đợt này; file của đợt này sạch.
- `web/`: `npx vitest run` → 67 files, **861 passed**.

## Vòng review 2026-12-10

Lý do: review thấy năm thẻ (`may in`, `nac`, `alerting`, `authorization`, `product design`) trùng chữ thường của JD ("we may in some cases", ...), và cần hàng rào cho `ad`, `index`, `mang` trong ngữ cảnh khác.

RED (chạy thật trên dữ liệu trước khi sửa): `uv run pytest tests/domain/test_gh348_vocab.py -q` → **3 failed, 20 passed** (23 test; thêm 6 test: hai test năm thẻ, bốn ca `ad`/`index`/`mang`, và kỳ vọng `scan_skip` 15 khóa). Đỏ: `..._review_nam_the_chi_tra_the_khong_quet_trong_jd` (năm thẻ còn trong `scan_terms`, "we may in some cases" ra lượt nhắc), `..._review_nam_the_van_tra_ra_ma_...` (năm khóa chưa nằm trong `scan_skip` của quyết định), `..._ac3_the_chung_chung_...` (đếm 15). Bốn ca `ad`/`index`/`mang` xanh sẵn (hàng rào).

Sửa: thêm năm khóa vào `scan_skip` của `skills_seed.json` và `quyet-dinh-2026-12-10.json` (kèm `note_review`); ánh xạ thẻ không đổi.

GREEN: `tests/domain/test_gh348_vocab.py` + `test_gh340_leadership.py` → **38 passed**. `skill_gaps.py --after` chạy lại: số không đổi (645 khóa có mã, 420 loại trừ, 0 chưa giải quyết, 46.966 → 48.484 lượt nhắc, 62,9% → 64,9%). Suite đầy đủ sau vòng này: tests/api 1821 passed; steps+db+tools+domain 1331 passed (trước 1325, thêm 6 test); phần còn lại 533 passed; `ruff check haido_api haido_core tests` sạch.

## Không đo được trong PR này

- AC1 trên prod chờ deploy (T020). Đã đo 2026-12-11, xem mục dưới.
- Tỷ lệ lượt nhắc có mã theo vai trò sau đợt này: cần `skill_gaps.py` trên prod sau deploy (T020). Đã đo 2026-12-11, xem mục dưới.

Ghi chú: bằng chứng quét lại cho AC4 (và #340 AC3) là `tests/steps/test_gh283_ingest_classify.py::test_dat29_d3_doi_tu_vung_thi_ingest_ke_tiep_quet_lai_tin_trong_cua_so`; quét lại trên prod đã kiểm 2026-12-11 (T020, mục dưới). Việc tiếp theo ngoài phạm vi (đổi `classify_version`, phân loại lại): thêm `notion`, `sharepoint`, `wireframing`, `power_apps` vào `non_technical_skills` và `testrail` vào `qa_software_skills` trong `config/classify.toml`.

- `gaps-2026-12-10.json` chỉ giữ kỹ năng có từ 20 tin (như `gaps-2026-11-20.json` của #278; `roles` giữ nguyên). Bản đầy đủ 8,8 MB vượt giới hạn quét của GitGuardian; đầu ra `skill_gaps.py --after ... --min-postings 20` của hai bản giống hệt nhau.

## Kiểm trên prod (2026-12-11, T020)

Không đổi code; chỉ đo. `tools/vocab/skill_gaps.py` chạy chỉ đọc trong container `haido-prod-api-1` (image `sha-32b14c5`, main sau #401, đã gồm PR #397): snapshot 2026-12-11, 6.362 tin IT trong cửa sổ 60 ngày, `vocab_version` `seed-2026-12-10` (273 mã). Cả 10.046 dòng `job_posting_facts` của snapshot đã mang `seed-2026-12-10` (ingest đã quét lại), và `stat_skill_rates` cũng vậy.

- **326 khóa đã quyết định 2026-12-10**: không khóa nào còn trong danh sách khóa từ 20 tin chưa có mã, chưa loại trừ; danh sách đó chỉ còn 10 khóa mới dưới đây.
- **Khóa mới vượt 20 tin ở snapshot 2026-12-11** (chưa có mã, chưa loại trừ): 10 khóa: `servicenow` 21, `sit` 21, `capacity planning` 20, `internet` 20, `phan quyen truy cap` 20, `tu duy san pham` 20, `vault` 20, `viec lam thuc tap sinh tai ba ria-vung tau` 20, `viec lam thuc tap sinh tai binh duong` 20, `viec lam thuc tap sinh tai ho chi minh` 20.
- **AC1**: theo câu chữ cũ ("snapshot mới nhất") thì chưa đạt vì 10 khóa trên. Người dùng chọn 2026-12-11 sửa AC1 thành snapshot quyết định 2026-12-10 (đạt) và chuyển việc rà thẻ mới sang #403 (gồm 10 khóa này). Không sửa code cho khớp AC.
- **AC4 (tỷ lệ theo vai trò trước và sau)**: tổng 52.664 / 144.212 lượt nhắc thẻ có mã (36,5%), trước là 35,2% trên snapshot 2026-12-10. Bảng đầy đủ ở `docs/data/vocabulary.md`. Hai cột đo trên hai snapshot liền nhau; Mobile giảm nhẹ 36,9% → 36,8%, còn mọi vai trò khác tăng.
