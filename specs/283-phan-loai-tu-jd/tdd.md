# TDD: Phân loại tin ở bước ingest từ chức danh và nội dung JD (#283)

## Lệnh test

```bash
export HAIDO_TEST_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido_test
uv run pytest tests/domain/test_gh283_posting_text.py tests/domain/test_gh283_mapping.py \
  tests/domain/test_gh283_classify_roles.py tests/domain/test_gh283_classify_levels.py \
  tests/core/test_gh283_classify_config.py tests/steps/test_gh283_ingest_classify.py \
  tests/db/test_gh283_facts_labels.py -q
```

## Danh sách hành vi

1. `requirement_text` giữ mục yêu cầu và nhiệm vụ, bỏ mục quyền lợi, giới thiệu công ty, địa điểm; không có tiêu đề thì giữ hết; che "khoa học máy tính"; cắt `max_text_chars`.
2. `find_mentions` tìm cụm dài trước, không chồng lấn, đếm mọi lượt; `map_mentions` đưa bí danh Anh/Việt về một mã, chuỗi lạ `None`; "C/C++" ra `c` và `cpp`.
3. Từ vựng giữ 100 mã cũ; không có bí danh mơ hồ (`sap`, `lan`, `san`, `pic`, `soc`, `solid`, `less`, `word`).
4. Số năm: số tháng có cấu trúc của nguồn > giá trị bước trích > luật đọc mục yêu cầu (yêu cầu chính, khoảng lấy đầu dưới); "không yêu cầu kinh nghiệm" → 0; số năm ngoài ngữ cảnh kinh nghiệm bị bỏ.
5. Vai trò: cụm vai trò cụ thể trong chức danh thắng cụm chung; chức danh chung dùng bằng chứng kỹ năng; không có cụm nào cần ≥ 4 kỹ năng kỹ thuật để là IT; cụm không thuộc IT thắng trừ khi vai trò cụ thể đứng trước; nghệ sĩ/đồ họa không thuộc IT; QA của phòng thử nghiệm không có kỹ năng kiểm thử phần mềm không thuộc IT.
6. Các lỗi đã thấy ở research.md đều có test: Ba Vì, khoa học máy tính, chăm sóc, cybersecurity, an ninh thông tin, e-commerce, mạng di động 4G/5G, CNC, game artist, Product Manager, Experienced (non-manager).
7. Chức danh con theo vai trò; không khớp thì `None`.
8. Cấp: chữ cấp của nguồn → chức danh → số năm (bảng #134) → "không xác định"; không ra Intern/Lead từ số năm; "Product Manager" không phải cấp Lead.
9. Luật đọc từ `config/classify.toml`, sai thì `ConfigError` nêu khóa; mọi nhãn vai trò có mã trong `[labels.role]`.
10. Ingest lưu nhãn, mã kỹ năng có số lượt, số năm, `classify_version`; làm mới tin trong cửa sổ có phiên bản luật cũ; không thêm phiên bản khi đã đúng.
11. Aggregate dùng nhãn đã lưu; hàng không có nhãn của luật hiện tại thì phân loại từ trường đóng.
12. Migration 0007 là head, có hạ cấp; không cột text/jsonb nào của schema `haido` chứa chuỗi đánh dấu của mô tả.
13. Cùng đầu vào và cấu hình thì cùng nhãn, không phụ thuộc thứ tự lô.

## RED (2026-11-13)

Chạy thật trên Postgres local (`haido_test`, cổng 5433), code chưa đổi.

- `uv run pytest <6 file domain/core/steps> -q` → **6 lỗi collection**: `ImportError: cannot import name 'load_classify_config'` (posting_text, classify_roles, classify_levels, ingest_classify), `ImportError: cannot import name 'DEFAULT_CLASSIFY_PATH'` (classify_config), `ModuleNotFoundError: No module named 'haido_core.domain.mapping'` (mapping).
- `uv run pytest tests/db/test_gh283_facts_labels.py -q` → **3 failed, 1 passed**: head vẫn là 0006, chưa có cột `role`…`classify_version`, chưa có 0007 để hạ cấp. Test chuỗi đánh dấu xanh sẵn vì ingest cũ chưa đọc mô tả; nó đứng làm hàng rào cho code mới.

## GREEN (2026-11-13)

Thứ tự sửa: từ vựng → `posting_text`, `mapping` → `classify.toml`, bộ đọc config, `classify.py`, `registry.py`, `REGISTRY.md` → bảng, migration 0007, `snapshot_store` → `scraper_source`, `ingest` → bước `aggregate`.

Sửa test trong lúc GREEN (lỗi của test, không đổi hành vi):

- `test_gh283_thieu_khoa_thi_configerror_neu_khoa`: `replace("classify_version", …, 1)` thay vào dòng chú thích đầu file; đổi thành thay `classify_version = "`.
- `FULLSTACK_JD` của `test_gh283_classify_roles.py`: JD mẫu ban đầu chỉ cho Frontend 4 điểm (dưới ngưỡng 6 đã hiệu chỉnh trên dữ liệu thật), nghiêng hẳn Backend; thêm Redux, HTML, CSS cho đúng một JD fullstack.
- `test_gh283_ingest_classify.py`: `job_postings` có khóa `id`, không phải `posting_id`.

Test cũ đổi vì hành vi đổi theo spec (không AC nào của issue cũ hỏng):

| Test | Issue | Vì sao |
|---|---|---|
| `tests/domain/test_ad2_registry.py::test_ad2_khong_nhan_van_ban_day_du_va_khong_import_framework` | #3 (không có `specs/`) | `PostingFacts` có thêm `text`, `skills`, `years_min`; test nay kiểm `REGISTRY.md` nói "được nhận văn bản JD đầy đủ" và "không gọi mô hình" |
| `tests/core/test_ad10_rules_config.py::test_ad10_bang_nhan_khop_voi_luat_cua_bo_phan_loai` | #6 | So nhãn vai trò sau `report_as` |
| `tests/core/test_fr13_skill_seed.py::test_fr13_danh_sach_moi_du_va_ma_hop_le` | #205 | Trần 150 mã → 400 (225 mã) |
| `tests/steps/test_ad4_ingest.py::test_ad4_doc_nguon_khong_cham_cot_van_ban_va_khong_ghi_vao_bang_scraper` | #6 | Bỏ dòng "nguồn không chứa chữ description"; phần "mô tả không xuống bảng, bảng scraper không đổi" giữ nguyên. `FakeReader` có thêm `read_facts` |
| `tests/db/test_ad4_snapshot_schema.py::test_ad4_cot_dung_thiet_ke_va_khong_co_cot_van_ban_jd` | #6 | Thêm năm cột nhãn vào danh sách cột |
| `tests/steps/test_dat20_aggregate_step.py::test_dat20_nguon_chi_it_…` | #93 | "Nhân viên kinh doanh" nay là không thuộc IT (cụm "kinh doanh"); ví dụ đổi sang "Chuyên viên sản phẩm" (không mang cụm nào) để giữ ý "nguồn chỉ-IT, chức danh không rõ vai trò là Other" |
| `test_dat20_stat_tables.py`, `test_fr33_stat_city_shares_level.py`, `test_fr33_stat_years.py` (kiểm head) | #93, #163, #280 | Head là 0007 |

Kết quả: `uv run pytest -q` → **875 passed**; hai lượt `-m determinism` 6 passed mỗi lượt.

## Đo trên mẫu tự gán nhãn — đợt 1 (2026-11-13)

`tools/classify_eval/`: 180 tin của bản sao local (snapshot 12/11): 120 ngẫu nhiên, 30 chức danh nhắc AI, 30 chức danh có cụm AI/ML chặt (đợt AI đầu chỉ ra 16 tin AI/ML hoặc khoa học dữ liệu thật theo nhãn tay, nên lấy thêm). Tổng 43 tin AI/ML hoặc khoa học dữ liệu. Nhãn tay ở `labels.csv` (mã băm URL, vai trò, số năm), không có văn bản JD.

| Bộ | Đúng vai trò | Đúng mã trên bản đồ | IT precision* | IT recall* |
|---|---|---|---|---|
| Luật cũ | 49% | 54% | 69% | 55% |
| Luật mới (`classify-2026-11-13.1`) | 81% | 84% | **82%** | 93% |
| Bước trích (Haiku) | 85% | 93% | 99% | 97% |

\* trên 120 tin ngẫu nhiên. AI/ML gộp Data Scientist: luật cũ P 97% / R 65%, luật mới 98% / 98%, bước trích 100% / 95%. Số năm (109 tin đọc được): luật mới khớp 94%, bước trích 92%.

IT precision 82% chưa đạt SC-001 (≥ 90%). Tin lệch tập trung: TopDev bị coi là nguồn chỉ-IT (10 tin ngân hàng, xây dựng, điện thành Other), "quality control" trong cụm không thuộc IT, cụm "network" quá rộng, thiếu "systems administrator", "máy chủ", "(qa)", "applied ai scientist", " ui ", và chức danh lãnh đạo IT (CTO, Solution Architect) bị coi là không thuộc IT khi mô tả ít kỹ năng.

## RED đợt 2 (2026-11-13)

Thêm `test_gh283_loi_tu_mau_tu_gan_nhan` (12 trường hợp lấy từ tin lệch ở trên). Chạy trên `classify.toml` trước khi sửa (sinh lại từ script sinh ban đầu, cộng hai chỉnh tay đã có): **12 failed, 53 passed**.

## GREEN đợt 2 (2026-11-13)

`classify.toml` → `classify-2026-11-13.2`: bỏ `topdev` khỏi `it_only_sources`; bỏ "quality control" khỏi `non_it_phrases`, thêm "khách hàng doanh nghiệp/cá nhân", "quan hệ khách hàng"; Hạ tầng bỏ "network" đứng riêng, thêm "network engineer/administrator", "quản trị viên máy chủ", "máy chủ", "systems administrator/engineer"; QA thêm "(qa)"; AI/ML thêm "ai scientist", "applied ai"; UI/UX thêm " ui "; BA thêm "lead - product"; `art_phrases` thêm "video editor"; khóa mới `generic_it_titles` (CTO, Solution Architect…: luôn là Other). Code: `ClassifyConfig.generic_it_titles` và một nhánh trong `_role`.

`tests/domain`, `tests/core` → 358 passed. Đo lại trên cùng mẫu:

| Bộ | Đúng vai trò | Đúng mã trên bản đồ | IT precision | IT recall |
|---|---|---|---|---|
| Luật mới (`classify-2026-11-13.2`) | 94% | 97% | 97% | 100% |

Số này lạc quan vì luật được sửa theo chính mẫu này. Để kiểm, gán nhãn thêm **40 tin ngẫu nhiên ngoài mẫu** (seed 2830, `labels_holdout.csv`) **sau khi** luật đã chốt, không sửa luật theo chúng:

| Bộ (mẫu giữ riêng, 40 tin) | Đúng vai trò | Đúng mã trên bản đồ | IT precision | IT recall |
|---|---|---|---|---|
| Luật cũ | 38% | 48% | 65% | 42% |
| Luật mới | **85%** | 85% | **95%** | **81%** |
| Bước trích | 86% | 92% | 96% | 92% |

Số năm trên mẫu giữ riêng (23 tin đọc được): luật mới 22/23, bước trích 19/23. IT recall 81% dưới SC-001 (≥ 85%) trên mẫu giữ riêng: 5 tin bị coi là không thuộc IT đều là việc quản lý dự án/quản trị ("Technical Program Manager", "Giám đốc dự án phát triển sản phẩm số", kiểm toán CNTT, LiveOps game, quản trị LMS). Mẫu chỉ có 26 tin IT nên sai số lớn; không sửa luật theo mẫu này để nó còn là phép thử.

## Trước/sau trên snapshot 12/11/2026 của bản sao local

Gỡ snapshot 12/11 khỏi bản sao `haido_preview`, chạy lại `ingest → lifecycle → aggregate → publish` bằng code mới (`classify-2026-11-13.2`). Số đếm theo cụm, phạm vi toàn quốc, `years = any`.

| Vai trò (mã bản đồ) | Trước: mọi cấp / mới vào nghề / % không rõ cấp | Sau |
|---|---|---|
| Tất cả | 2233 / 136 / 68,4% | 3748 / 711 / 13,3% |
| AI/ML | 107 / 11 / 59,8% | 208 / 41 / 14,9% |
| Backend | 386 / 7 / 57,3% | 470 / 56 / 13,8% |
| QA | 282 / 31 / 65,2% | 292 / 77 / 9,9% |
| DevOps | 138 / 8 / 67,4% | 214 / 23 / 11,7% |
| Data Engineer | 86 / 3 / 58,1% | 134 / 18 / 14,9% |
| Data Analyst | 109 / 6 / 73,4% | 140 / 22 / 15,0% |
| Mobile | 65 / 0 / 67,7% | 91 / 15 / 9,9% |
| Frontend | 72 / 3 / 59,7% | 73 / 10 / 8,2% |
| Embedded | 52 / 7 / 80,8% | 82 / 17 / 28,0% |
| Other | 936 / 60 / 75,4% | 2044 / 432 / 13,2% |

Other lớn vì BA/PO/PM, Hạ tầng, Security, Fullstack, UI/UX, Game báo cáo như Other tới #284 (`report_as`); trong kho các nhãn này tách riêng.

Thời gian và bộ nhớ: `ingest` 14,1 giây cho 2716 quan sát cộng phần làm mới (6255 dữ kiện mới; lần đầu sau deploy mọi tin trong cửa sổ đều được phân loại lại); đỉnh heap Python 32 MB (`tracemalloc`). `lifecycle` 1,8 giây, `aggregate` 3,2 giây, `publish` 1,1 giây.

## Kết quả cuối

| Lệnh | Kết quả |
|---|---|
| `uv run pytest <7 file của #283> -q` | xanh |
| `uv run pytest -q` (Postgres local) | **887 passed** |
| `PYTHONHASHSEED=0 uv run pytest -q -m determinism` | 6 passed |
| `PYTHONHASHSEED=1 uv run pytest -q -m determinism` | 6 passed |
| `uv run ruff check .` | All checks passed |
| `uv run python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7` | 8 pass, 2 skip (có hạn), 0 fail |
| `uv run alembic heads` | `0007_haido_classify_at_ingest (head)` |

## REFACTOR

`plan_ingest` và phần làm mới dùng chung `FactLabeler` (một chỗ tạo từ vựng, bộ ánh xạ, bộ phân loại). Bản sao luật v1 ở `tools/classify_eval/classify_v1.py` đổi tên method thành `label_v1` để registry vẫn đóng (cổng AD-2).

## Đợt 2026-11-13 — #284 bảy nhãn mới có mã riêng

Lý do: #284 làm rỗng `[report_as]` của `config/classify.toml` và thêm bảy mã vào `config/rules.toml`. Nhãn lưu ở `job_posting_facts` không đổi, `classify_version` không đổi.

- RED: `test_gh283_moi_nhan_vai_tro_co_ma_trong_rules_sau_report_as` (đòi Data Scientist → `ai_ml` qua `report_as`) và `test_gh283_aggregate_dung_nhan_da_luu` (đòi Data Scientist trong ô `ai_ml`) đỏ.
- GREEN: đổi kỳ vọng sang mã riêng (`data_scientist`, `fullstack`); `uv run pytest -q` → 908 passed.

## Đợt 2026-11-13 — #285 34 tỉnh, Remote, Nước ngoài

Lý do: #285 đổi mã nơi (`classify.toml` thay ba thành phố bằng 34 tỉnh, thêm Remote, Nước ngoài, dòng địa chỉ; `classify_version` `classify-2026-11-13.3`; nơi lưu ở `job_posting_facts.city`). Không AC nào của issue này đổi.

- RED: `test_gh283_migration_0007_noi_tiep_0006_va_la_head_duy_nhat` đỏ vì head là 0008.
- GREEN: sửa kỳ vọng theo mã nơi mới; `uv run pytest -q` → 947 passed; `npx vitest run` → 166 passed.

## Đợt 2026-11-16 (theo #101)

Lý do: #101 sửa `haido_core/steps/ingest.py` và `haido_core/db/snapshot_store.py` (xem đợt 2 bên dưới: `vocab_version` và quét lại khi từ vựng đổi), `haido_core/steps/aggregate.py`, `haido_core/db/tables.py`. `tests/db/test_gh283_facts_labels.py` đổi kỳ vọng head Alembic từ 0008 sang 0009; `tests/steps/test_gh283_ingest_classify.py` thêm hai test quét lại khi từ vựng đổi. Không thêm hành vi mới nào của issue này, không AC nào đổi. Hành vi mới (quét lại khi từ vựng đổi) có đợt riêng bên dưới.

Chạy lại thật sau thay đổi (đợt 2 của #101): `uv run pytest tests/steps/test_gh283_ingest_classify.py tests/db/test_gh283_facts_labels.py tests/steps/test_gh284_aggregate_vai_tro_moi.py -q` → **15 passed**. Toàn bộ `uv run pytest -q` → **1194 passed**.

## Đợt 2026-11-16 — #101 D3: quét lại khi từ vựng đổi

Lý do: người dùng quyết định (D3) rằng `ingest` quét lại kỹ năng của tin trong cửa sổ khi phiên bản từ vựng đổi, giống lệch `classify_version`. Dữ kiện có thêm cột `vocab_version`; không AC nào của #283 đổi.

- Lệnh: `HAIDO_TEST_DATABASE_URL=... uv run pytest tests/steps/test_gh283_ingest_classify.py tests/db/test_gh283_facts_labels.py tests/steps/test_gh284_aggregate_vai_tro_moi.py -q`.
- Hành vi: (a) từ vựng đổi phiên bản thì dữ kiện trong cửa sổ có phiên bản mới mang `vocab_version` mới; (b) dữ kiện cũ NULL cũng được quét lại; (c) chạy lại cùng từ vựng không thêm phiên bản.
- RED: hai test (a) và (b) đã viết cùng đợt với code ở đợt làm trước; không chạy RED trên cây chưa sửa. Bằng chứng thay thế là đột biến: bỏ hai điều kiện `vocab_version` khỏi `stale_in_window` thì **2 test fail** (đúng hai test trên), khôi phục thì xanh.
- GREEN: ba file trên → **15 passed** (chạy lại thật). Toàn bộ `uv run pytest -q` → **1194 passed**, không skip.

## Đợt 2026-11-17 (#166): file dùng chung đổi, hành vi của issue này không đổi

Lý do: #166 (hình response `skill-roles`) sửa file mà issue này từng đụng: `haido_core/vocab/skills.py` (thêm `find_seed_skill`; `load_vocabulary`, quét JD không đổi). Thay đổi: từ vựng quét JD không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #166 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `t166_test`) → 1510 passed, không skip; `cd web && npx vitest run` → 22 files, 293 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Chạy lại (2026-11-17, #302)

#302 sửa `config/rules.toml` (`[sources].auto` thêm `topcv`, `config_version` lên `2026-11-17.1`), `tests/core/test_ad10_rules_config.py` và `tests/steps/test_ad4_ingest.py` (ví dụ nguồn chạy tay đổi từ `topcv` sang `linkedin`). Không đổi scenario của issue này.

- `uv run pytest -q` → 1018 passed, 217 skipped.

## Đợt 2026-11-17 (#151, #106, #103): file dùng chung đổi, AC của issue này không đổi

Lý do: tỷ lệ kỹ năng thật (#151), phép 2 `select_cell` (#106) và ràng buộc lớp đọc (#103) sửa file mà issue này từng đụng:

  - `haido_core/domain/REGISTRY.md` (ghi thân hàm phép 2);
  - `haido_core/domain/registry.py` (`CellChoice.label` nới thành `str | None`, thêm `CellChoice.order` có mặc định);

Hành vi và AC của issue này không đổi: thay đổi chỉ thêm (phương thức `skill_rates` thật, trường `order` có mặc định, một biến môi trường ở prod, một đoạn tài liệu); `city_shares`, `newcomer_roles`, `learning_path`, `skill_roles` của `StatMarket` giữ nguyên. Chi tiết: `specs/151-ty-le-ky-nang-that/plan.md`.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #151, #106, #103 nằm ở `specs/151-ty-le-ky-nang-that/tdd.md`, `specs/106-chon-o-quay-ve/tdd.md`, `specs/103-api-doc-ty-le-that/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx151_test`, không skip) → 1580 passed; `cd web && npx vitest run` → 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

Cập nhật sau review (đợt 2, 2026-11-17): trong `StatMarket` chỉ `skill_rates` đổi thêm (404 khi ô không có hàng tỷ lệ, `n_scanned` nhất quán, chữ nhãn); hành vi và AC của issue này vẫn không đổi. RED và GREEN: `specs/151-ty-le-ky-nang-that/tdd.md` đợt 2.

## Đợt #102 (2026-11-19): θ có phiên bản, AC của issue này không đổi

Lý do: #102 đóng băng θ (`config/theta.toml`, `theta-1` = 0,3/0,1), thêm `snapshots.theta_version` (migration 0010) và `meta.thresholds.theta_version`, sửa file mà issue này từng đụng: `config/rules.toml`, `haido_core/config.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/steps/aggregate.py`, `tests/core/test_ad10_rules_config.py`, `tests/db/test_ad4_snapshot_schema.py`, `tests/db/test_dat20_stat_tables.py`, `tests/db/test_fr33_stat_city_shares_level.py`, `tests/db/test_fr33_stat_years.py`, `tests/db/test_gh283_facts_labels.py`.
Giá trị θ không đổi nên số, nhóm và hành vi của issue này không đổi; test chỉ thêm `theta_version` vào ngưỡng hoặc đổi head migration mong đợi sang 0010. Riêng `tests/core/test_ad10_rules_config.py`: `rules.toml` không còn `theta_core`/`theta_common` nên `BASE` dùng `theta_version`, và các ca kiểm θ cũ (thiếu khóa, giá trị ngoài [0, 1], `theta_common > theta_core`) đã chuyển sang `tests/core/test_gh102_theta_dong_bang.py`, nay kiểm trên `config/theta.toml`. RED, GREEN và đột biến: `specs/102-dong-bang-theta/tdd.md`.

## Đợt #278 (2026-11-23): từ vựng 265 mã, AC của issue này không đổi

Lý do: #278 sửa `skills_seed.json` (40 mã mới, bí danh, 6 thẻ ghép, `scan_skip` 22 → 58 từ, `version` `seed-2026-11-23`) và `skills.py`, hai file mà issue này từng đụng. 100 mã cũ (và cả 225 mã của `seed-2026-11-13`) còn nguyên; `test_gh283_100_ma_cu_van_con`, `test_gh283_khong_co_bi_danh_mo_ho_khi_bo_dau` và `test_dat29_d3_doi_tu_vung_thi_ingest_ke_tiep_quet_lai_tin_trong_cua_so` xanh không đổi.

Hành vi quét đổi theo dữ liệu: bốn khóa chuyển từ mã cũ sang mã mới (`infrastructure as code` từ `terraform` sang `infrastructure_as_code`, `can bus` từ `protocols_hw` sang `can_bus`, `tu duy phan tich` và `tu duy logic` từ `problem_solving` sang `analytical_thinking`), và tên Việt "Phát triển API" nay là một cụm quét được. Một test đổi kỳ vọng: `tests/domain/test_gh283_posting_text.py::test_gh283_giu_muc_yeu_cau_va_nhiem_vu_bo_quyen_loi_va_gioi_thieu` giữ nguyên câu mẫu gốc "Phát triển API bằng Docker" (lượt đầu của #278 đã đổi câu sang "Phát triển dịch vụ bằng Docker" để né; đợt review 2026-11-23 khôi phục lại). Kỳ vọng nay nói thẳng hành vi mới: `{"api": 1, "docker": 1, "python": 2}`, vì "Phát triển API" là tên Việt của mã `api` và mã được tìm thấy qua cụm đó (`api` đứng riêng vẫn trong `scan_skip`). RED: với câu gốc và kỳ vọng cũ `{"docker": 1, "python": 2}` test đỏ vì dư `api` (chạy thật `_skills(...)` ra `{'api': 1, 'docker': 1, 'python': 2}`); GREEN sau khi đổi kỳ vọng. Không AC nào của #283 đổi.

RED, GREEN và đột biến: `specs/278-ma-ky-nang-thuong-gap/tdd.md`.

## Đợt #217 (2026-11-25): lộ trình học thành chủ đề

Lý do: sửa file mà issue này từng đụng (trong số `fake_market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tools/gates/check_gates.py`, `web/lib/learning-path.ts`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/217-man-lo-trinh/tdd.md` đợt 4.

## Đợt #216 (2026-11-25): lộ trình thật trong StatMarket

Lý do: sửa file mà issue này từng đụng (trong số `stat_market.py`, `check_gates.py`, `envelope-meta.md`, `compose.prod.yml`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/216-lo-trinh-that/tdd.md`.

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `config/rules.toml`, `haido_core/config.py`, `tests/core/test_ad10_rules_config.py`.

**Hành vi của issue này**: không đổi; không AC nào của #283 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt 2026-12-01 (#164)

Sửa code dùng chung theo #164 (kiểu làm việc: `job_posting_facts.work_model`, bốn số `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` của `stat_cells`, migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005). Hành vi của issue này không đổi, không AC nào đổi. Test "head duy nhất" và test cột của các file liên quan được cập nhật sang 0011 và cột mới. RED/GREEN của đợt này ở `specs/164-kieu-lam-viec/tdd.md`; toàn bộ test cũ của issue này vẫn xanh trong lần chạy toàn bộ cuối đợt.

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/classify.toml` (thêm mục `[languages]`, `classify_version` thành `classify-2026-12-07.1`); `config/rules.toml` (`config_version` thành `2026-12-07.1`); `haido_core/config.py` (đọc mục `[languages]` vào `ClassifyConfig`); `haido_core/db/snapshot_store.py` (ghi và đọc `stat_language_shares`, đọc cột `languages`); `haido_core/db/tables.py` (thêm cột `job_posting_facts.languages` và bảng `stat_language_shares`); `haido_core/domain/classify.py` (`ClassifyConfig` có thêm trường `languages`); `haido_core/steps/aggregate.py` (ghi `stat_language_shares`); `haido_core/steps/ingest.py` (lưu nhãn `languages` của tin). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) đổi:

- `tests/db/test_gh283_facts_labels.py`: head Alembic mong đợi thành `0012_haido_language_shares`; chạy bản cũ trên code mới: 1 đỏ (head là 0012).

RED: là các số đỏ ở trên, đo ngày 2026-12-07 bằng cách chạy bản test cũ (lấy từ HEAD) trên code mới; không test nào đỏ vì hành vi của issue này đổi. GREEN: bản test hiện hành xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/core/test_ad10_rules_config.py`; `tests/db/test_ad4_snapshot_schema.py`; `tests/db/test_dat20_stat_tables.py`; `tests/db/test_fr33_stat_city_shares_level.py`; `tests/db/test_fr33_stat_years.py`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`check_gates`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `haido_core/db/snapshot_store.py` (ghi `stat_skill_pairs` trong `replace_stats`); `haido_core/db/tables.py` (thêm bảng `stat_skill_pairs`); `haido_core/steps/aggregate.py` (gọi `aggregate_skill_pairs` và ghi `stat_skill_pairs`) | file test: `tests/db/test_ad4_snapshot_schema.py` (thêm `stat_skill_pairs` vào tập bảng mong đợi); `tests/db/test_dat20_stat_tables.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_fr33_stat_years.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`); `tests/db/test_gh283_facts_labels.py` (head Alembic mong đợi thành `0017_haido_skill_pairs`)). Hành vi và AC của issue này không đổi. RED: bản test cũ (assert head Alembic `0016_merge_user_data_language`) chạy trên code có migration 0017: đỏ vì head là `0017_haido_skill_pairs`, đo ngày 2026-12-08 (4 test head của issue này hoặc dùng chung, xem `specs/117-ky-nang-di-cung/tdd.md`); không test nào đỏ vì hành vi của issue này đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_core/domain/REGISTRY.md` (thêm một câu: phép 5 có thân hàm ở `percentiles.py`). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/db/tables.py` (thêm bảng `stat_posting_distributions`); `haido_core/db/snapshot_store.py` (`replace_stats` nhận thêm `posting_distributions` (xóa, kiểm tổng, ghi cùng transaction)); `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô); `tests/db/test_ad4_snapshot_schema.py` (thêm bảng vào danh sách); `tests/db/test_dat20_stat_tables.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_city_shares_level.py` (head Alembic 0017 → 0018); `tests/db/test_fr33_stat_years.py` (head Alembic 0017 → 0018); `tests/db/test_gh283_facts_labels.py` (head Alembic 0017 → 0018). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `haido_core/config.py`, `haido_core/db/scraper_source.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/steps/aggregate.py`, `haido_core/steps/ingest.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

Đợt 2026-12-10 (#340, #348): từ vựng đổi phiên bản (`seed-2026-12-10`, 273 mã; `skills_excluded.json` 420 dòng; fixture `skills.json` và `posting-read-*.json` sinh lại); hành vi của issue này không đổi. Xem `specs/340-lanh-dao-khong-phai-ban-lanh-dao/` và `specs/348-ma-ky-nang-sau-278/`.
