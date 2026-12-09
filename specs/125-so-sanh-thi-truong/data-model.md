# Data model: #125

Không đổi bảng, cột hay revision Alembic. Head vẫn là head hiện có (`0017_haido_skill_pairs` hoặc head mới hơn của issue khác).

Thêm một file dữ liệu giả `haido_api/fixtures/fake_posting_market.json` (không phải bảng). Hình response `PostingMarket` không đổi (chốt ở #230); chỉ sửa mô tả.

Việc còn lại cho nguồn thật (ngoài đợt này): một bảng `stat_*` ghi phân bố (snapshot, ô, thước đo, giá trị, số tin) cho `experience_years`, `skill_count`, `salary` (VND một tháng), do bước tổng hợp ghi, kèm migration mới.

## Đợt 2026-12-08: nguồn `stat`

Revision mới `0018_haido_posting_distributions` (nối `0017_haido_skill_pairs`, head duy nhất). Bảng mới `haido.stat_posting_distributions`:

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `snapshot_id`, `role`, `branch`, `seniority`, `years`, `scope` | date, text | Khóa ô; khóa ngoại tới `stat_cells` |
| `measure` | text | `experience_years` \| `skill_count` \| `salary` (CHECK) |
| `value` | double precision | Số năm, số kỹ năng, hoặc lương VND một tháng; `>= 0` |
| `n` | integer | Số cụm có giá trị đó; `>= 1` (thưa) |

Khóa chính: khóa ô + `measure` + `value`. Chỉ ô toàn quốc, số năm `any` có hàng. Ghi bởi `replace_stats` cùng transaction với `stat_cells` (xóa trước `stat_cells` vì khóa ngoại). Chưa có hàng `salary` (kho chưa lưu lương). Không đổi bảng hay cột nào khác.

## Đợt 2026-12-09 (#191)

`haido.job_posting_facts` thêm hai cột `salary_vnd_month` (integer, NULL được) và `salary_version` (text, NULL được), revision `0019_haido_fact_salary`. Không đổi bảng hay cột nào khác của issue này. Xem `specs/191-luong-theo-cap/data-model.md`.
