# Research: #125 So với tin tương tự

Đợt này làm nhanh (deadline). Đã mở và đối chiếu ba hàm dưới đây ở commit ghim; tham khảo cách tính, không chép code.

| Nguồn (commit ghim) | Lấy gì | Không lấy gì, vì sao |
|---|---|---|
| SciPy `percentileofscore`, [scipy/stats/_stats_py.py#L2086 @ 2eda1ce](https://github.com/scipy/scipy/blob/2eda1ceb453877ab5f709c5bc6b0639531f873c7/scipy/stats/_stats_py.py#L2086) | `kind='mean'`: trung bình của điểm "weak" (nhỏ hơn hoặc bằng) và "strict" (nhỏ hơn), tức nhỏ hơn cộng nửa số bằng. Đây là hạng giữa của `percentile_rank` | Không thêm SciPy làm phụ thuộc của API cho một hàm vài dòng |
| NumPy `percentile`, [numpy/lib/_function_base_impl.py#L4096 @ c7ec841](https://github.com/numpy/numpy/blob/c7ec8415ddf60962cea8a183baaaa25fca4aea35/numpy/lib/_function_base_impl.py#L4096) | Phương pháp mặc định `'linear'` (kiểu 7 của Hyndman và Fan) cho P25, P75 của lương | Không dùng NumPy trong domain: các phép của registry chỉ import registry |
| SciPy `bootstrap`, [scipy/stats/_resampling.py#L301 @ 2eda1ce](https://github.com/scipy/scipy/blob/2eda1ceb453877ab5f709c5bc6b0639531f873c7/scipy/stats/_resampling.py#L301) | Khoảng `method='percentile'`: phân vị 2,5 và 97,5 của thống kê trên các lần lấy mẫu lại | SciPy mặc định BCa và ghi chú rằng `'percentile'` "rarely the best". Giữ `'percentile'` vì cần tất định, rẻ (1000 lần, n dưới 100) và màn chỉ in hai đầu như một gợi ý; nếu #105 cần chặt hơn thì đổi sang BCa trong `percentiles.py`, không đổi chữ ký |
