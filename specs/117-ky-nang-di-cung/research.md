# Research: cặp kỹ năng cùng xuất hiện trong tin tuyển dụng (#117)

Tìm nhanh bằng `gh search repos` (từ khóa job skills co-occurrence, skill pairs), đọc README. Không chép mã nào.

## gmontaletti/skillviz, commit `8431137ad6deb01065de70e2a49227a281096a62`

Gói R đếm đồng xuất hiện kỹ năng từ tin tuyển dụng trực tuyến (`compute_cooc_matrix()`, `filter_relative_risk()`), có lọc theo nghề. Lấy (đọc README, không đọc mã): ma trận đồng xuất hiện theo tin (mỗi tin một lần cho một cặp), tính riêng cho từng nghề, và lọc để chỉ giữ cặp đủ mẫu. Không lấy: chỉ số rủi ro tương đối và phát hiện cộng đồng (ta chỉ cần top cặp của một vai trò); phân loại ESCO.

## Jana-Abdelwahed/Tech-Market-Demand-Skill-Trend-Forecaster, commit `c0d3fe031505480af64085603e91341394c592ce`

Dùng đếm đồng xuất hiện, xác suất có điều kiện và PMI để gợi ý kỹ năng nên học tiếp. Lấy (đọc README): "xác suất có điều kiện" gần với việc ta lọc theo một kỹ năng và liệt kê kỹ năng đi cùng. Không lấy: PMI (xếp theo độ bất ngờ, đẩy kỹ năng hiếm lên đầu; người học cần "bao nhiêu tin có cả hai trên tổng tin", dễ hiểu và khớp quy ước tỷ lệ của `skill-rates`), KMeans nhóm vai trò (ta đã có vai trò cố định).

## 2dubs/Job-Skills-Extraction, commit `4b45df6eab25e471e902a68ff1e4a4ebe8527434`

Đếm tần suất kỹ năng theo tin (đã ghi ở `specs/115-ngoai-ngu-theo-vai-tro/research.md`). Lấy: mỗi tin một lần; đếm cặp bằng `itertools.combinations` trên tập kỹ năng đã sắp (ta dùng đúng cách này, tập đã giao với từ vựng). Không lấy: chỉ đếm tần suất đơn, không có cặp.

## Kết luận

Cách đếm cặp bằng tổ hợp hai trên tập kỹ năng của mỗi cụm là chuẩn; phần của ta là dân số của ô entry, quy tắc hợp theo cụm, mẫu số là cụm đã quét (như `skill_rates`), cổng 30 và lưu thưa theo snapshot. Hai repo đầu chỉ được đọc mô tả và README (không đọc mã), không chép mã nào.
