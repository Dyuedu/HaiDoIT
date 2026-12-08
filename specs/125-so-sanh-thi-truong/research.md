# Research: #125 So với tin tương tự

Đợt này làm nhanh (deadline). Đã mở và đối chiếu ba hàm dưới đây ở commit ghim; tham khảo cách tính, không chép code.

| Nguồn (commit ghim) | Lấy gì | Không lấy gì, vì sao |
|---|---|---|
| SciPy `percentileofscore`, [scipy/stats/_stats_py.py#L2086 @ 2eda1ce](https://github.com/scipy/scipy/blob/2eda1ceb453877ab5f709c5bc6b0639531f873c7/scipy/stats/_stats_py.py#L2086) | `kind='mean'`: trung bình của điểm "weak" (nhỏ hơn hoặc bằng) và "strict" (nhỏ hơn), tức nhỏ hơn cộng nửa số bằng. Đây là hạng giữa của `percentile_rank` | Không thêm SciPy làm phụ thuộc của API cho một hàm vài dòng |
| NumPy `percentile`, [numpy/lib/_function_base_impl.py#L4096 @ c7ec841](https://github.com/numpy/numpy/blob/c7ec8415ddf60962cea8a183baaaa25fca4aea35/numpy/lib/_function_base_impl.py#L4096) | Phương pháp mặc định `'linear'` (kiểu 7 của Hyndman và Fan) cho P25, P75 của lương | Không dùng NumPy trong domain: các phép của registry chỉ import registry |
| SciPy `bootstrap`, [scipy/stats/_resampling.py#L301 @ 2eda1ce](https://github.com/scipy/scipy/blob/2eda1ceb453877ab5f709c5bc6b0639531f873c7/scipy/stats/_resampling.py#L301) | Khoảng `method='percentile'`: phân vị 2,5 và 97,5 của thống kê trên các lần lấy mẫu lại | SciPy mặc định BCa và ghi chú rằng `'percentile'` "rarely the best". Giữ `'percentile'` vì cần tất định, rẻ (1000 lần, n dưới 100) và màn chỉ in hai đầu như một gợi ý; nếu #105 cần chặt hơn thì đổi sang BCa trong `percentiles.py`, không đổi chữ ký |

## Đợt 2026-12-08: lưu phân bố ở bảng thống kê

Đợt này làm nhanh, không chép code ngoài. Câu hỏi: lưu gì để API tính phân vị mà không đọc bảng tin.

| Cách | Lấy hay không, vì sao |
|---|---|
| Lưu bảng tần số (giá trị, số tin) theo ô và thước | **Lấy.** Số năm và số kỹ năng là số nguyên nhỏ, nên bảng thưa rất ngắn; từ bảng tần số dựng lại đúng mẫu, nên phép 5 (kiểu 7, hạng giữa, bootstrap) cho cùng số như bản giả và `build_market` không đổi. Cùng mẫu "dày theo ô" với `stat_skill_rates` (#101) trong repo. |
| Lưu sẵn vài mốc (P25, P50, P75, P90) | Không lấy: mốc (hạng của một giá trị bất kỳ) và khoảng bootstrap cần cả phân bố; mốc cố định cũng không trả được "X/30". |
| Tính bằng `percentile_cont` của Postgres lúc đọc | Không lấy: phải đọc `job_*` từ API (cấm theo AD-7) và lệch kiểu với phép 5 ở bản giả. |
| Sketch xấp xỉ (t-digest, KLL) | Không lấy: cỡ ô vài trăm tin, giá trị rời rạc; xấp xỉ chỉ thêm sai số và phụ thuộc. |
