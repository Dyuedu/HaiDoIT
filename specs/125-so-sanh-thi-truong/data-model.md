# Data model: #125

Không đổi bảng, cột hay revision Alembic. Head vẫn là head hiện có (`0017_haido_skill_pairs` hoặc head mới hơn của issue khác).

Thêm một file dữ liệu giả `haido_api/fixtures/fake_posting_market.json` (không phải bảng). Hình response `PostingMarket` không đổi (chốt ở #230); chỉ sửa mô tả.

Việc còn lại cho nguồn thật (ngoài đợt này): một bảng `stat_*` ghi phân bố (snapshot, ô, thước đo, giá trị, số tin) cho `experience_years`, `skill_count`, `salary` (VND một tháng), do bước tổng hợp ghi, kèm migration mới.
