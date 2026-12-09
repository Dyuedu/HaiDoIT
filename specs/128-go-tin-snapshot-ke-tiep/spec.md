# Gỡ tin từ snapshot kế tiếp

Input: https://github.com/Dyuedu/HaiDoIT/issues/128

Status: In progress

## Scenarios

Ghi thời điểm nhận và phản hồi; kiểm mốc 48 giờ. Loại URL đã duyệt khỏi đầu vào tổng hợp và từ chối publish nếu nhận thay đổi sau tổng hợp. Snapshot đã chốt bất biến.

Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

Đợt 2026-12-09 (#191): sửa file chung với issue này (`haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.
