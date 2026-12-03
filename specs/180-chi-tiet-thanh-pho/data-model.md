# Data model: hình response chi tiết thành phố (#180)

Không đổi. Không bảng, cột hay revision Alembic nào thay đổi.

Nguồn giả đọc mục `city_detail` mới của `haido_api/fixtures/fake_market.json`: `city_detail[thành phố][cấp[.y<N>]]` là danh sách ô `{seniority, role, n, seniority_mix, work_model}`, `work_model` là `[remote, hybrid, onsite, unstated]` hoặc `null` (chưa đo). Cột `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` của `stat_cells` (migration 0011, #164) là nguồn thật ở #181.
