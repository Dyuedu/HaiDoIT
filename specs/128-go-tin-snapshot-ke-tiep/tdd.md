# Red–Green

## RED 2026-12-06

pytest lỗi thu thập do chưa có module removal.

## GREEN cục bộ 2026-12-07

Kiểm ghi yêu cầu, mốc 48 giờ và ngày áp dụng trên PostgreSQL đã qua. Quy trình phản hồi hộp thư cần vận hành thử.

## Đồng bộ PR #378 với main

RED: CI Python tại 692b7f2 báo ba lỗi so khớp schema và một lỗi kiểm tra dọn tag image. Sau khi nhập main, test head duy nhất cũng đỏ do migration ngoại ngữ và migration ngân sách là hai head riêng.

GREEN: 65 test PostgreSQL qua, gồm schema, nâng và hạ migration. Revision 0016 hợp nhất hai lịch sử migration. Test schema vẫn kiểm đủ bảng PostgreSQL và đối chiếu các bảng đã đăng ký trong SQLAlchemy metadata. Test deploy kiểm tra thêm hai image crawler theo danh sách dọn tag hiện hành.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `haido_core/steps/aggregate.py` (gọi `aggregate_skill_pairs` và ghi `stat_skill_pairs`)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_core/steps/aggregate.py` (bước `aggregate` ghi thêm phân bố số năm và số kỹ năng của ô). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.
