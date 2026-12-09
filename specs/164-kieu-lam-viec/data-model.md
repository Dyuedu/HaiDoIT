# Data model: kiểu làm việc (#164)

## Migration `0011_haido_work_model` (nối `0010_haido_snapshot_theta`)

### `haido.job_posting_facts`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| **work_model** | text, null | **mới**. `remote`, `hybrid`, `onsite`, `unstated`; ghi bởi `ingest` cùng `classify_version`. `null` ở hàng cũ (chưa phân loại) |

### `haido.stat_cells`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| **remote_n**, **hybrid_n**, **onsite_n**, **unstated_n** | integer, null | **mới**, không mặc định, không cột sinh. Số cụm của ô theo kiểu làm việc của tin đại diện. NULL cả bốn là chưa đo (ô ghi trước 0011 hoặc bởi người ghi cũ) |

CHECK `stat_cells_work_model_sum`: `(cả bốn NULL) OR (cả bốn NOT NULL AND mỗi số >= 0 AND remote_n + hybrid_n + onsite_n + unstated_n = n)`. Hàng một phần NULL bị từ chối.

Vì sao NULL chứ không phải cột sinh `unstated_n`: cột sinh đọc ô chưa đo là "không nêu" (ô cũ thành `unstated_n = n`), trộn "chưa tính" với "tin không nêu". NULL giữ hai ý này tách nhau, mà các nơi ghi thẳng `stat_cells` mà chưa biết kiểu làm việc (test và seed cũ) vẫn hợp lệ. `aggregate` ghi cả bốn số. Hàng cũ giữ NULL sau nâng cấp; người đọc (#180, #181) coi NULL là "chưa đo". Tỷ trọng = số / `n`; ô `n = 0` không có tỷ trọng.

Hạ cấp bỏ CHECK và bốn cột, rồi bỏ `work_model`.

## Phiên bản dữ kiện: `work_model` có thuộc phiên bản không?

Có. `FactVersion.work_model` nằm trong so sánh `current != fact.version()` của `ingest`. Đêm đầu tiên không sinh thêm hàng nào ngoài số hàng mà việc tăng `classify_version` đã sinh: `classify_version` đổi (`classify-2026-12-01.2`) nên mọi tin còn quan sát trong cửa sổ 60 ngày bị `stale_in_window` chọn và có một phiên bản mới; tin thấy trong đêm đó có một phiên bản vì `version()` đổi. Vậy số hàng mới của đêm đầu bằng số tin có quan sát trong cửa sổ (mỗi tin một hàng), giống đêm đầu của #283 và #285. Tin đã rời cửa sổ trước khi chạy giữ NULL, `aggregate` không đếm chúng (không nằm trong cửa sổ). Số cụ thể: prod đo ngày 01/12/2026 có khoảng 8.768 tin trong cửa sổ 60 ngày, nên đêm đầu sau triển khai thêm khoảng 8.768 hàng dữ kiện mới (một lần duy nhất, do `classify_version` tăng; các đêm sau chỉ thêm hàng khi dữ kiện đổi). Lệnh `ingest` trả `facts_added` để đối chiếu.

## `aggregate`

Mỗi ô lấy kiểu làm việc của tin đại diện của cụm (như mọi chỉ số khác của ô; các thành viên bất đồng thì đại diện thắng). Kiểu của tin luôn là `work_model` đã lưu, bất kể `classify_version` của dữ kiện; NULL đếm là `unstated`. Kho không có JD nên `aggregate` không bao giờ tính lại kiểu làm việc (các nhãn khác của dữ kiện cũ vẫn tính lại từ chức danh, địa điểm như cũ). Mọi ô `aggregate` ghi có đủ bốn số cộng bằng `n`.

## `config/classify.toml`

`classify_version` → `classify-2026-12-01.2`. Khóa mới: `work_model_sources`, `hybrid_patterns`, `remote_patterns`, `onsite_patterns` (biểu thức chính quy có ngữ cảnh làm việc), `work_model_masks`, `remote_hedges` (cụm nhiều chữ). `remote_phrases` giữ nguyên cho thành phố Remote (#285), không dùng cho kiểu làm việc.

## `config/rules.toml`

`config_version` `2026-11-27.2` thành `2026-12-01.1`, cùng lúc với `classify_version` (AD-10; #283 FR-005 và kịch bản 4: đổi luật phân loại thì đổi cả hai, như #283-#285). Không giá trị nào khác của `rules.toml` đổi.

## Fixture web

`config_version` nằm trong response của `posting-check` nên bảy file `web/tests/fixtures/posting-check-*.json` (backend.intern-have, backend.junior-have, backend.junior, backend.unknown-fee, data_engineer.entry-have, ready-full, ready-sparse) được sinh lại với `2026-12-01.1`, theo cách của #230 (xem `specs/230-hinh-soi-tin/data-model.md`, mục Fixture); `tests/api/test_ad17_web_fixtures.py` xác nhận khớp response của API giả. Vitest chạy lại.

## Đợt 2026-12-09 (#191)

`haido.job_posting_facts` thêm hai cột `salary_vnd_month` (integer, NULL được) và `salary_version` (text, NULL được), revision `0019_haido_fact_salary`. Không đổi bảng hay cột nào khác của issue này. Xem `specs/191-luong-theo-cap/data-model.md`.
