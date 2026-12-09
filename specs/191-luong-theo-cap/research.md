# Research: #191

Tìm repo GitHub công khai đọc chuỗi lương tiếng Việt ("12 - 18 triệu", "Tới 75 triệu", "Thỏa thuận") thành số (tìm "topcv", "vietnamworks salary", "vietnamese salary normalize", "job salary vnd usd normalize"; kết quả ít). Hai repo thu tin TopCV xem được:

| Repo (commit) | Lấy | Không lấy, vì sao |
|---|---|---|
| [tunguyenn99/crawl-topcv-jobs@597180f](https://github.com/tunguyenn99/crawl-topcv-jobs/blob/597180f75196a72b76794bbe3893dd83243e9a21/scripts/scrape_topcv_company.py) | Xác nhận TopCV hiện lương ở nhãn `label.title-salary` và trang chi tiết "Mức lương" là chuỗi chữ; repo giữ nguyên chuỗi (`salary_list`, `detail_salary`). | Không có bộ giải số nào để lấy: repo chỉ chép chuỗi. |
| [tienlonghungson/IT-Jobs-TopCV-Crawler@96ff56d](https://github.com/tienlonghungson/IT-Jobs-TopCV-Crawler/blob/96ff56de7150417249c22f0f3adbaf92d3a7e332/crawler.py) | Cùng điều trên: lương là cột chuỗi của bảng kết quả. | Không đọc chuỗi thành số, không xử lý "Tới", USD, theo năm. |

Kết luận: không có bộ giải nào dùng lại được, nên bộ giải viết từ chính các định dạng thật trên prod (2026-12-08, `public.jobs.salary`: TopCV, CareerLink, ITnavi, VietnamWorks) làm ca kiểm, và luật của DEC-10 #136. Phần bỏ dấu tiếng Việt dùng `unicodedata` của thư viện chuẩn.

## Đường làm mới tin cũ (không cần backfill)

Cách #176 (ngoại ngữ) và #101 (từ vựng) làm tin cũ có nhãn mới: `FactLabeler.label` chạy lại ở `_refresh_labels` với dữ kiện đọc từ `ScraperPostgresReader.read_facts` cho các tin `stale_in_window` (có quan sát trong cửa sổ, không quan sát sau S, nhãn mới nhất khác phiên bản hiện hành hoặc NULL). #191 thêm `salary_version` vào điều kiện cũ đó, nên một lượt `ingest` kế tiếp điền lương cho mọi tin còn trong cửa sổ, kể cả tin không có quan sát hôm đó. Test: `tests/steps/test_gh191_salary_ingest.py::test_ad4_gh191_duong_lam_moi_tin_cu_trong_cua_so_co_gia_tri_sau_mot_lan_ingest`.
