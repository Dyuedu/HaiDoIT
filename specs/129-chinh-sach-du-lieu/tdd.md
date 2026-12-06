# Red–Green

## RED 2026-12-06

Vitest: 1 suite chưa chạy do thiếu route; pytest: 1 failed do API trả 404.

## GREEN cục bộ 2026-12-07

Test giao diện và API chính sách đã qua. Chrome localhost hiện trang ở 360×640.

## RED và GREEN môi trường CI 2026-12-07

CI không thu được test FR-47 vì import thư viện HTTP chỉ cài ở scraper. API và crawler dùng chung module cấu hình không phụ thuộc HTTP; runner API chỉ kiểm tra cấu hình và User-Agent sinh ra.
