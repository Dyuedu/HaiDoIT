# Research: so sánh kỹ năng theo cấp bậc (#118)

Tìm nhanh bằng `gh search repos` (từ khóa job skills by seniority, junior vs senior skill demand), đọc README. Không chép mã nào.

## dominikgabrych/analiza-rynku-IT, commit `104a3d9f2fcf313deab1d67063708d5db39abb3c`

Công cụ phân tích thị trường IT: trích cấp bậc, kỹ năng, lương từ tin, rồi dùng SQL cho thấy "nhà tuyển dụng đòi gì ở mỗi cấp, từ thực tập đến senior". Lấy (đọc README, không đọc mã): nguyên tắc "mỗi con số có cỡ mẫu; mẫu nhỏ thì ghi chưa đủ dữ liệu" (khớp cổng 30 và nhãn "X/30" ở AC3), và cách so kỹ năng theo từng cấp liền nhau. Không lấy: LLM trích dữ liệu (ta đã có `aggregate` đếm sẵn), so với toàn thị trường IT, lương theo cấp (chờ #136).

## beatriz-valio/job-market-analytics-warehouse, commit `4af8f15c8c3c172e9ba10c2a6852c6ac27a21609`

Kho phân tích tin tuyển dụng công nghệ: kỹ năng, cấp bậc, công cụ, xu hướng nghề. README chỉ một dòng nên chỉ lấy ý: tách số đếm theo cấp khỏi tỷ lệ kỹ năng theo cấp thành hai thước đo. Không lấy gì khác (không có mô tả cách so hai cấp).

## Kết luận

Hai repo chỉ được đọc mô tả và README, không đọc mã, không chép mã nào. Phần của ta: số tin mỗi cấp là số đếm không bị ẩn; kỹ năng tăng chỉ so hai cấp liền kề, cả hai phải đủ 30 tin đã quét; xếp theo mức tăng tỷ lệ (hiệu hai tỷ lệ đã lưu) nhưng chỉ trả hai tỷ lệ; không dự đoán thời gian hay khả năng lên cấp (AC5).
