# TDD: "Lãnh đạo" đứng riêng không phải kỹ năng lãnh đạo (#340)

## Lệnh test

```bash
export HAIDO_TEST_DATABASE_URL=postgresql+psycopg://<user>:<mật khẩu>@127.0.0.1:5433/haido_test
uv run pytest tests/domain/test_gh340_leadership.py -q
```

Đủ bộ: ba lượt `uv run pytest tests/api -q`; `... tests/steps tests/db tests/tools tests/domain -q`; `... tests -q --ignore=tests/api --ignore=tests/steps --ignore=tests/db --ignore=tests/tools --ignore=tests/domain`; `uv run ruff check haido_api haido_core tests tools`.

## Danh sách hành vi

1. AC1: "chuyên gia, lãnh đạo nội bộ", "Ban lãnh đạo", "đội ngũ lãnh đạo", "Lãnh đạo công ty" không ra `leadership`; "kỹ năng lãnh đạo", "khả năng lãnh đạo", "quản lý nhóm", "tư duy lãnh đạo, vai trò lãnh đạo nhóm", "leadership skills", "kinh nghiệm lãnh đạo đội ngũ", "dẫn dắt nhóm" vẫn ra.
2. `lanh dao` tra ra `leadership` nhưng không nằm trong `scan_terms`; sáu bí danh mới và các bí danh cũ còn.
3. AC3: `version` khác `seed-2026-11-23` và bằng `load_vocabulary().version`.
4. AC2: đo tỷ lệ tin có `leadership` trên mẫu 2026-11-05 trước và sau (không phải test; số bên dưới).

## RED (2026-12-10)

Chạy thật trên dữ liệu chưa đổi (`seed-2026-11-23`), cùng lượt với test của #348: `uv run pytest tests/domain/test_gh340_leadership.py tests/domain/test_gh348_vocab.py -q` → **25 failed, 7 passed** (hai file). Riêng file này **9 failed, 6 passed**:

| Test | Vì sao đỏ |
|---|---|
| `..._cum_ban_lanh_dao_va_cum_chung_khong_ra_leadership` (5 ca) | `lanh dao` còn được quét, cả năm câu ra `leadership` |
| `..._cum_noi_dung_ky_nang_van_ra_leadership[Biết dẫn dắt nhóm]` | bí danh `dan dat nhom` chưa có |
| `..._lanh_dao_khong_nam_trong_tu_duoc_quet_nhung_van_tra_the` | `lanh dao` còn trong `scan_terms` |
| `..._bi_danh_cu_cua_leadership_con_nguyen` | sáu bí danh mới chưa có (`KeyError`) |
| `..._ac3_doi_tu_vung_thi_phien_ban_doi` | `version` còn `seed-2026-11-23` |

Sáu ca xanh sẵn là hàng rào cho hành vi cũ ("kỹ năng lãnh đạo", "khả năng lãnh đạo", "quản lý nhóm"... vẫn ra `leadership`).

## GREEN (2026-12-10)

Sửa `haido_core/vocab/skills_seed.json` (`scan_skip` thêm `lanh dao`; `leadership` thêm sáu bí danh; `version` `seed-2026-12-10`): `tests/domain/test_gh340_leadership.py` **15 passed** (cùng `test_gh348_vocab.py`: 32 passed).

## AC2: tỷ lệ tin có `leadership` trên mẫu 2026-11-05

Đường quét thật của `ingest` (`FactLabeler.label`): `requirement_text(description, load_classify_config())` rồi `skill_counts(body, vocab, mapper)`. Văn bản lấy từ trường `description` của `scraper/data/raw/2026-11-05/{topdev,vietnamworks}.jsonl` (1.784 tin có văn bản). Lưu ý: ingest thật đọc `coalesce(description_consolidated, description)` (`haido_core/db/scraper_source.py:109`); mẫu chỉ có `description`.

| | Tin có `leadership` | Tỷ lệ |
|---|---:|---:|
| Trước (`seed-2026-11-23`) | 56 / 1.784 | 3,14% |
| Sau (`seed-2026-12-10`) | 47 / 1.784 | 2,63% |

Hòa số: 986/1.784 của issue và 944 của ta là đếm trên văn bản thô, phần lớn là dòng quyền lợi VietnamWorks "chuyên gia, lãnh đạo nội bộ". Trên đường ingest thật (`requirement_text` rồi `skill_counts`), chỉ 13/1.784 tin còn chứa "lanh dao" và không tin nào là câu mẫu đó (chạy lại bằng script tạm ngoài repo, 2026-12-10: trước 56, sau 47, "raw lanh dao" 944, "req lanh dao" 13). Nói thẳng: tác dụng thực tế nhỏ, 9 tin, khoảng 0,5 điểm phần trăm.

9 tin bị bỏ không phải đều là câu mẫu: khoảng 7 là nhắc công ty hoặc cấp trên ("phối hợp với lãnh đạo", "ban lãnh đạo", "hỗ trợ lãnh đạo", "phục vụ ban lãnh đạo"), còn 2 là yêu cầu thật ("lãnh đạo và quản lý toàn bộ ...", "lãnh đạo toàn bộ hoạt động ...") và được ghi là âm tính giả chấp nhận. Rủi ro chấp nhận thêm: bí danh `lanh dao doi` có thể khớp "lãnh đạo đội bóng", `lanh dao nhom` có thể khớp "báo cáo cho lãnh đạo nhóm" (hiếm; danh sách đã duyệt được giữ).

## AC3: quét lại

`version` đổi được test ở đây; việc `ingest` kế tiếp quét lại tin trong cửa sổ được chứng minh bằng `tests/steps/test_gh283_ingest_classify.py::test_dat29_d3_doi_tu_vung_thi_ingest_ke_tiep_quet_lai_tin_trong_cua_so`. Quét lại trên prod kiểm 2026-12-11 (T020), xem mục dưới.

## Kiểm trên prod (2026-12-11, T020)

Không đổi code; chỉ đo, chỉ đọc, trong container `haido-prod-api-1` (image `sha-32b14c5`, main sau #401, đã gồm PR #397).

- **Quét lại**: cả 10.046 dòng `job_posting_facts` của snapshot 2026-12-11 mang `vocab_version` `seed-2026-12-10`.
- **Số tin có `leadership`**: 995 / 10.046 dòng (mọi dòng của snapshot, không chỉ tin IT trong cửa sổ). Không so được với số trước trên prod: bảng chỉ giữ dữ kiện ở snapshot mới nhất (snapshot 2026-12-10 chỉ còn 127 dòng), nên số trước/sau của AC2 vẫn là số đo trên mẫu 2026-11-05.
- **Khớp từ cụm nào** (đọc lại văn bản của 995 tin bằng `ScraperPostgresReader.read_facts`, rồi `requirement_text` và `find_mentions` với từ vựng hiện hành; một tin có thể khớp nhiều cụm): `leadership` 476, `mentoring` 210, `quan ly doi` 182, `coaching` 152, `quan ly nhom` 68, `ky nang lanh dao` 60, `team management` 35, `kha nang lanh dao` 31, `dan dat nhom` 24, `lanh dao doi` 12, `vai tro lanh dao` 8, `kinh nghiem lanh dao` 6, `lanh dao nhom` 4, `tu duy lanh dao` 4. **Không tin nào khớp "lanh dao" đứng riêng** (0 / 995). Tỷ lệ cao hơn mẫu (khoảng 9,9% so với 2,63%); chưa đo nguyên nhân, nhưng phần lớn lượt khớp là bí danh có sẵn trước #340 (`leadership`, `mentoring`, `coaching`, `quan ly doi`), và tập đo khác mẫu (mọi nguồn, mọi dòng của snapshot).
