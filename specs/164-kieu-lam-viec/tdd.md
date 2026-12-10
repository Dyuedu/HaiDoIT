# TDD: Kiểu làm việc của tin và tỷ trọng theo ô (#164)

## Lệnh test

```bash
export HAIDO_TEST_DATABASE_URL=postgresql+psycopg://<user>:<mật khẩu>@127.0.0.1:5433/haido_test
uv run pytest tests/domain/test_gh164_work_model.py tests/domain/test_gh164_aggregate_work_model.py \
  tests/steps/test_gh164_work_model_steps.py tests/db/test_gh164_work_model_columns.py \
  tests/tools/test_gh164_ad7_work_model.py -q
```

## Danh sách hành vi

1. Trường có cấu trúc của nguồn (ITviec) thắng chữ trong JD; chữ lạ ở trường đó thì đọc chữ.
2. Từng loại cụm: hybrid, remote, onsite; vừa remote vừa onsite là hybrid; không tín hiệu là `unstated`, không phải onsite.
3. Dương tính giả: remote control, remote desktop, remote team, hybrid app, hybrid cloud, "remotely", dòng "hỗ trợ làm việc từ xa khi cần".
4. `ingest` lưu `work_model`; đổi `classify_version` thì phân loại lại các tin trong cửa sổ.
5. `aggregate`: mọi ô có bốn số cộng bằng `n` (thành phố, toàn quốc, vai trò, cấp lọc, mốc số năm); NULL là `unstated`.
6. Migration 0011: cột, CHECK, hạ cấp; head duy nhất là 0011.
7. AD-7: bốn số chỉ xuất hiện ở bước aggregate, kho, bảng, migration.

## RED (2026-12-01)

Chạy thật, code chưa đổi (thiết kế đầu: bốn cột mặc định 0 kèm CHECK tổng bằng n).

- `tests/domain/test_gh164_work_model.py` → **39 failed** (`PostingFacts` chưa có `full_text`, `source_work_model`).
- `tests/domain/test_gh164_aggregate_work_model.py` → **lỗi collection** (`CountedPosting` chưa nhận `work_model`).
- `tests/steps/test_gh164_work_model_steps.py` → **3 failed** (chưa có cột `work_model`).
- `tests/db/test_gh164_work_model_columns.py` → **5 failed** (chưa có migration 0011).
- `tests/tools/test_gh164_ad7_work_model.py` → 2 passed ngay (chưa có chỗ nào nhắc bốn số); kiểm bằng đột biến bên dưới.
- Sáu test "head duy nhất" cũ đổi sang 0011 → **6 failed**.

## GREEN (2026-12-01)

Sau khi viết code: bộ test mới và các test db sửa đều xanh. Thiết kế đầu (CHECK tổng bằng n, mặc định 0) làm **11 test cũ đỏ** vì chúng ghi thẳng `stat_cells` với n > 0 (đợt 2 bên dưới).

## Đợt 2 (2026-12-01): đổi `unstated_n` thành cột sinh

Lý do: CHECK tổng bằng n với mặc định 0 từ chối mọi chỗ ghi `stat_cells` chưa biết kiểu làm việc (11 test db và api cũ đỏ). Đổi: `unstated_n` là cột sinh `n - remote_n - hybrid_n - onsite_n`, CHECK `unstated_n >= 0`. Test cột viết lại (bốn số cộng bằng n vì unstated là phần còn lại; ba số cộng quá n bị CHECK chặn; không ghi trực tiếp được `unstated_n`).

- GREEN: 5 file mới → **58 passed**.
- Toàn bộ lần chạy 1: 2295 passed, **8 failed**. Nguyên nhân: tăng `config_version` của `rules.toml` làm 7 test khớp fixture web đỏ (bỏ lần tăng đó, giữ web nguyên) và `test_ad2_registry` liệt kê đúng trường của `PostingFacts` (thêm hai trường mới vào test).
- Sau sửa: `tests/api/test_ad17_web_fixtures.py`, `tests/domain/test_ad2_registry.py`, `tests/core/test_ad10_rules_config.py` → **182 passed**.

## Đột biến (mỗi lần chạy 5 file mới, rồi khôi phục nguyên văn)

| Đột biến | Kết quả |
|---|---|
| Bỏ ưu tiên trường ITviec (`if mapped is not None` → `if False`) | 7 failed |
| Không tín hiệu thành onsite (`unstated` → `onsite` ở bộ phân loại) | 17 failed |
| NULL thành onsite ở `aggregate` | 1 failed |
| Bất biến tổng (`unstated_n=0` ở `CellRow`) | 4 failed |
| Bỏ luật hybrid (remote và onsite) | 4 failed |
| AD-7: thêm `remote_n` vào `haido_api/_probe.py` | 1 failed |

## Đợt review (2026-12-01)

Lý do: review của người dùng, bảy mục. Đợt này chỉ thêm, không xóa các đợt trên (đợt 2 ở trên nói `unstated_n` là cột sinh: thiết kế đó nay được thay bằng bốn cột NULL được).

### Hành vi

1. Phiên bản: `config_version` của `rules.toml` tăng cùng `classify_version` (AD-10, #283 FR-005); fixture web sinh lại.
2. "Chưa đo" khác "không nêu": bốn số NULL được; cả bốn NULL là chưa đo; một phần NULL, tổng sai, số âm bị CHECK từ chối; hàng cũ giữ NULL sau nâng cấp; `aggregate` ghi đủ bốn số cộng bằng `n`.
3. `aggregate` không tính lại kiểu làm việc: dữ kiện `classify_version` cũ mà `work_model = remote` vẫn đếm remote; NULL đếm `unstated`.
4. Luật chữ đòi ngữ cảnh làm việc (hybrid, onsite, remote, N ngày hai thứ tự, mask theo biên chữ, hedge nhiều chữ theo câu, xuyên một dòng, bảng ITviec thêm "on-site", "onsite", "remote - vietnam", "work from office"); mỗi ví dụ của review có test dương và âm.
5. Bằng chứng còn thiếu: nhóm cấp `entry` trong bước `aggregate`; chỉ `jobs.work_model` đổi thì có dòng dữ kiện mới; cụm bất đồng thì đại diện thắng.

### RED (chạy thật, code chưa đổi)

```bash
uv run pytest tests/domain/test_gh164_work_model.py tests/core/test_ad10_rules_config.py \
  tests/steps/test_gh164_work_model_steps.py tests/db/test_gh164_work_model_columns.py tests/db/test_dat20_stat_tables.py -q
```

- `tests/domain/test_gh164_work_model.py` (viết lại, 105 case) → **41 failed**: chữ trơn ("Hybrid lakehouse", "On-site deployment", "Remote Inc."...) bị đếm, "Hybrid work", "2 days WFH", "work from home 2 days a week", "Remote + office"... chưa khớp, hedge theo dòng thay vì theo câu.
- `tests/db/test_gh164_work_model_columns.py` + `test_dat20_stat_tables.py` → **13 failed** (cột `unstated_n` còn là cột sinh, NOT NULL, mặc định 0; chưa có CHECK một phần NULL).
- `tests/steps/test_gh164_work_model_steps.py` → **1 failed**: `test_gh164_aggregate_khong_tinh_lai_kieu_lam_viec_khi_classify_version_cu` (remote bị mất ở nhánh tính lại).
- `tests/core/test_ad10_rules_config.py` → **1 failed** (phiên bản `2026-11-27.2` chưa tăng). Bảy fixture web được sinh lại ngay sau khi tăng phiên bản, nên chưa quan sát lượt đỏ của `test_ad17_web_fixtures.py`.
- Đã xanh ngay khi viết (mục 5: nhóm cấp, chỉ đổi `jobs.work_model`, cụm bất đồng, bốn số không NULL): chứng minh bằng đột biến bên dưới.

### GREEN

- `tests/domain/test_gh164_work_model.py` → **105 passed**.
- Bốn file db/steps/domain của #164 và `tests/db` → **108 passed**; ba file đột biến (domain, steps, db) → **126 passed**.
- Toàn bộ `uv run pytest -q` → **2380 passed**. `uv run ruff check .` sạch. `check_gates` (AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24) → 10 pass. `alembic heads` → `0011_haido_work_model`. Vitest (web) → 522 passed (38 file).

### Đột biến (mỗi lần chạy các test #164 liên quan, rồi khôi phục nguyên văn)

| Đột biến | Kết quả |
|---|---|
| Mục 2: CHECK bỏ các điều kiện `IS NOT NULL` (một phần NULL lọt qua) | 3 failed |
| Mục 3: `_stored_or_fresh` trả nhãn tính lại khi `classify_version` khác | 1 failed |
| Mục 4a: hedge tìm trên cả đoạn thay vì trong câu | 1 failed |
| Mục 4b: bỏ lookahead `work onsite in <nước>` | 1 failed |
| Mục 4c: thêm mẫu `remote` trơn | 3 failed |
| Mục 4d: N ngày từ 1 đến 5 | 3 failed |
| Mục 5: `work_model` không nằm trong `FactVersion.version()` | 7 failed |
| Mục 5: bỏ nhóm cấp `entry` ở `aggregate_city_shares` | 5 failed |
| Mục 5: lấy tin cuối cụm thay vì tin đại diện | 1 failed |

### Đo trên 1.942 JD thật (`scraper/data/raw/2026-11-05/*.jsonl`, ngày 05/11/2026)

Phân bố: unstated 1.933, onsite 4, remote 3, hybrid 2 (chín tin có kiểu; luật đầu cho 35 lượt khớp, khoảng một nửa sai). Soát từng lượt khớp, trích tối đa 60 ký tự (đã bỏ dấu, không có dữ liệu cá nhân):

| Kiểu | Đoạn | Đúng? |
|---|---|---|
| hybrid | `che do lam viec hybrid danh rieng cho cbnv` | đúng |
| hybrid | `hybrid working policy, premium priv` | đúng |
| onsite | `hinh thuc lam viec: tai van phong con` | đúng |
| onsite | `employment type: full-time, on-site your role` | đúng |
| onsite | `work arrangement: full-time, onsite • experience` | đúng |
| onsite | `able to work full-time, on-site from monday to f` | đúng |
| remote | `wfh till further notice` | đúng nhưng tạm thời (ranh giới) |
| remote | tiêu đề `(...home-based/remote job)` | đúng |
| remote | tiêu đề `(...home-based/remote job)` (tin thứ hai) | đúng |

Độ chính xác 9/9 (một lượt ranh giới). Recall thấp có chủ ý: không đuổi recall.

## Đợt rà lại (2026-12-01)

Lý do: rà lại bản `classify` của #164 thấy bốn lỗi nhỏ (ReDoS ở mẫu `\s*[:\-]?\s*`, tìm câu bậc hai, che cụm chỉ khớp một dấu cách và chạy trên `text` thay vì `flat`, thiếu "…" ở ranh giới câu) và một chỗ ghi sai phiên bản trong `data-model.md`. Không đợt cũ nào bị xóa; không AC nào đổi.

Lệnh: `uv run pytest -q tests/domain/test_gh164_work_model.py` (thêm 24 test mới: 15 ReDoS, 1 thời gian tìm câu, 4 che cụm qua `wm`, 3 che cụm không `fold`, 1 dấu "…" — 129 pass sau khi sửa).

### RED (chạy thật, code chưa đổi)

- ReDoS: 15 test (5 từ khóa x 3 loại khoảng trắng, đầu vào 49.001 ký tự) treo quá 120 giây nên phải dừng tiến trình; đo riêng "che do" + 20.000 dấu cách mất 7,67 giây và "hinh thuc" + 20.000 dấu cách mất 8,0 giây (phiên bản `\s*[:\-]?\s*`).
- 1.800 dòng "wfh ... khi cần": 1 failed, 2,36 giây (ngưỡng 0,5 giây).
- Che cụm qua `wm`: 3 failed (`office/remote\ncontrol`, `office/hybrid\ncloud`, `office/remote \n control`); `office/remote  control` đã xanh vì `fold` gộp dấu cách, nên thêm 3 test không `fold`.
- Dấu "…": 1 failed (ra `unstated`, đáng lẽ `remote`).
- Tổng khi chạy bỏ nhóm ReDoS: 5 failed, 106 passed; sau khi thêm 3 test không `fold`, đột biến `any_space=False` làm 2 test của nhóm che cụm đỏ.

### GREEN

- Mẫu trong `config/classify.toml` (hybrid, remote, onsite) dùng lượng từ chiếm hữu `\s*+`, `\s++`.
- `_sentence_breaks` tính một lần mỗi văn bản, `_sentence_around` dùng `bisect_left`; chỉ tính khi có lượt khớp remote.
- Che cụm chạy trên `flat`, giữ nguyên độ dài, dấu cách giữa các chữ của cụm là `\s+`.
- `_SENTENCE_END` thêm "…".
- Thời gian sau khi sửa: "che do" + 20.000 dấu cách 0,012 giây (trước 7,67); "hinh thuc" 0,013 giây (trước 8,0); 1.800 dòng 0,018 giây (trước 2,36). 15 test ReDoS mỗi test dưới 0,05 giây.
- `tests/domain/test_gh164_work_model.py`: 129 passed.
- Toàn bộ: `uv run pytest -q` 2404 passed (một lần chạy riêng, không chạy song song); `ruff check .` sạch; 10 gate pass.

### Đột biến (mỗi lần chạy các test mới, rồi khôi phục nguyên văn, so byte với bản lưu)

| Mục | Đột biến | Kết quả |
|---|---|---|
| 1 ReDoS | hai mẫu `che do`... trở lại `\s*[:\-]?\s*` | đỏ (1 failed, 8,6 giây rồi dừng ở `-x`) |
| 2 Tìm câu | tính lại `_sentence_breaks` ở mỗi lượt khớp | đỏ (1 failed, 0,7 giây) |
| 3 Che cụm | `any_space=False` | đỏ (2 failed) |
| 4 Dấu "…" | bỏ "…" khỏi `_SENTENCE_END` | đỏ (1 failed) |

## Đợt 2026-12-03 (#180, #181): sửa test chung

Hành vi không đổi, AC vẫn đúng. Sửa `tests/tools/test_gh164_ad7_work_model.py` (thêm `haido_api/stat_market.py` vào nơi được đọc bốn cột; API chỉ đọc, không đếm).

## Đợt 2026-12-03 (#180, #181): thu hẹp cổng AD-7

Hành vi không đổi, AC vẫn đúng. `tests/tools/test_gh164_ad7_work_model.py` không còn cho cả `haido_api/stat_market.py` nhắc bốn cột: chỉ `haido_api/city_detail_read.py` (một hàm đọc cột đã ghi). Thêm hai test: không file nào của `haido_api` có `sum(`, `count(` hoặc `group by` cạnh `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n`; chỉ đúng một file của `haido_api` nhắc bốn cột. RED: 2 failed trước khi có module đọc (`stat_market.py` còn nhắc cột; module chưa có). GREEN: 2 passed cùng mutant `sum(remote_n)` và `onsite_n` thêm vào `stat_market.py` đều đỏ (3 và 2 failed), đã khôi phục.

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: #369 xoá `haido_pipeline/`; test AD-7 của #164 (vào `main` cùng lúc) vẫn liệt kê thư mục đó.

- RED: sau khi rebase lên `main`, `uv run pytest -q -x` → 1 failed: `test_gh369_khong_con_haido_pipeline_va_loadtest_o_goc` chỉ ra `tests/tools/test_gh164_ad7_work_model.py: haido_pipeline`.
- GREEN: bỏ `haido_pipeline` khỏi danh sách quét; `uv run pytest -q tests/tools/test_gh369_goc_repo.py tests/tools/test_gh164_ad7_work_model.py` → xanh.

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/classify.toml` (thêm mục `[languages]`, `classify_version` thành `classify-2026-12-07.1`); `config/rules.toml` (`config_version` thành `2026-12-07.1`); `haido_core/config.py` (đọc mục `[languages]` vào `ClassifyConfig`); `haido_core/db/snapshot_store.py` (ghi và đọc `stat_language_shares`, đọc cột `languages`); `haido_core/db/tables.py` (thêm cột `job_posting_facts.languages` và bảng `stat_language_shares`); `haido_core/domain/classify.py` (`ClassifyConfig` có thêm trường `languages`); `haido_core/domain/population.py` (`CountedPosting` có thêm trường `languages`); `haido_core/steps/aggregate.py` (ghi `stat_language_shares`); `haido_core/steps/ingest.py` (lưu nhãn `languages` của tin). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) đổi:

- `tests/db/test_gh164_work_model_columns.py`: head Alembic mong đợi thành `0012_haido_language_shares`; chạy bản cũ trên code mới: 1 đỏ (head là 0012).

RED: là các số đỏ ở trên, đo ngày 2026-12-07 bằng cách chạy bản test cũ (lấy từ HEAD) trên code mới; không test nào đỏ vì hành vi của issue này đổi. GREEN: bản test hiện hành xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/core/test_ad10_rules_config.py`; `tests/db/test_ad4_snapshot_schema.py`; `tests/db/test_dat20_stat_tables.py`; `tests/db/test_dat29_stat_skill_rates.py`; `tests/db/test_fr33_stat_city_shares_level.py`; `tests/db/test_fr33_stat_years.py`; `tests/db/test_gh283_facts_labels.py`; `tests/db/test_gh285_fact_city.py`; `web/tests/fixtures/posting-check-backend.intern-have.json`; `web/tests/fixtures/posting-check-backend.junior-have.json`; `web/tests/fixtures/posting-check-backend.junior.json`; `web/tests/fixtures/posting-check-backend.unknown-fee.json`; `web/tests/fixtures/posting-check-data_engineer.entry-have.json`; `web/tests/fixtures/posting-check-ready-full.json`; `web/tests/fixtures/posting-check-ready-sparse.json`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `haido_core/db/snapshot_store.py` (ghi `stat_skill_pairs` trong `replace_stats`); `haido_core/db/tables.py` (thêm bảng `stat_skill_pairs`); `haido_core/steps/aggregate.py` (gọi `aggregate_skill_pairs` và ghi `stat_skill_pairs`) | file test: `tests/db/test_ad4_snapshot_schema.py` (thêm `stat_skill_pairs` vào tập bảng mong đợi); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_years.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh164_work_model_columns.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh283_facts_labels.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh285_fact_city.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`)). Hành vi và AC của issue này không đổi. RED: bản test cũ (assert head Alembic `0016_merge_user_data_language`) chạy trên code có migration 0017: đỏ vì head là `0017_haido_skill_pairs`, đo ngày 2026-12-08 (7 test head của issue này hoặc dùng chung, xem `specs/117-ky-nang-di-cung/tdd.md`); không test nào đỏ vì hành vi của issue này đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_core/domain/REGISTRY.md` (thêm một câu: phép 5 có thân hàm ở `percentiles.py`). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml`, `web/tests/fixtures/posting-check-backend.junior.json` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/db/tables.py` (thêm bảng `stat_posting_distributions`); `haido_core/db/snapshot_store.py` (`replace_stats` nhận thêm `posting_distributions` (xóa, kiểm tổng, ghi cùng transaction)); `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô); `tests/db/test_ad4_snapshot_schema.py` (thêm bảng vào danh sách); `tests/db/test_dat20_stat_tables.py` (head Alembic 0017 → 0018); `tests/db/test_dat29_stat_skill_rates.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_years.py` (head Alembic 0017 → 0018); `tests/db/test_gh164_work_model_columns.py` (head Alembic 0017 → 0018); `tests/db/test_gh283_facts_labels.py` (head Alembic 0017 → 0018); `tests/db/test_gh285_fact_city.py` (head Alembic 0017 → 0018). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `haido_core/config.py`, `haido_core/db/scraper_source.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/population.py`, `haido_core/steps/aggregate.py`, `haido_core/steps/ingest.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

Đợt 2026-12-10 (#340, #348): từ vựng đổi phiên bản (`seed-2026-12-10`, 273 mã; `skills_excluded.json` 420 dòng; fixture `skills.json` và `posting-read-*.json` sinh lại); hành vi của issue này không đổi. Xem `specs/340-lanh-dao-khong-phai-ban-lanh-dao/` và `specs/348-ma-ky-nang-sau-278/`.
