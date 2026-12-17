# HaiDoIT — Power BI Skill-Market Dashboard

Thư mục này chứa báo cáo **Power BI Desktop** (`haidoit_skill_market.pbix`) phân tích nhu cầu kỹ năng và phân bổ tuyển dụng ngành CNTT Việt Nam từ dữ liệu thực tế của **HaiDoIT**.

## Dashboard Preview

![HaiDoIT Power BI Dashboard](dashboard_preview.png)

### Các chỉ số & biểu đồ chính
- **Bộ lọc tương tác (Dropdown Slicers):** Lọc chéo toàn trang theo `Role` (17 nhóm vị trí IT), `Seniority` (*Intern, Fresher, Junior, Mid, Senior, Lead*) và `Source` (8 nền tảng tuyển dụng).
- **4 KPI Cards:** `Total IT Postings` (6.755 tin IT hợp lệ), `Tracked Skills` (271 kỹ năng), `Recruitment Sources` (8 nguồn), `Provinces Covered` (30 tỉnh/thành).
- **Top Requested Skills:** Xếp hạng kỹ năng được yêu cầu nhiều nhất theo số tin tuyển dụng (hỗ trợ lọc riêng theo từng vị trí như *Data Analyst/BI*, *Backend*, *DevOps*...).
- **IT Job Postings by Role & Seniority:** Biểu đồ cột chồng so sánh quy mô tuyển dụng và cơ cấu cấp bậc ở từng vị trí.
- **IT Job Volume by Province & Postings Share by Recruitment Source:** Phân bổ địa lý và tỷ trọng dữ liệu theo 8 nguồn tuyển dụng.

---

## Mô hình dữ liệu (Data Model)

![HaiDoIT Data Model](data_model.png)

- **Nguồn dữ liệu:** Xuất từ PostgreSQL (`haido.job_posting_facts` + `haido.job_postings`), lấy snapshot mới nhất cho mỗi `posting_id` thành 2 file CSV chuẩn UTF-8 tại `bi/data/`:
  - `fact_jobs.csv`: Bảng trung tâm (mỗi dòng 1 tin tuyển dụng duy nhất).
  - `bridge_job_skills.csv`: Bảng cầu nối tách mảng JSONB `skills` thành từng cặp `(posting_id, skill, mention_count)`.
- **Làm sạch trên Power Query:** Chuẩn hóa bảng mã UTF-8 (`65001`), kiểu dữ liệu ngày/số và lọc bỏ các bản ghi `role = "không thuộc IT"`.
- **Quan hệ bảng (`1 : *`, Cross-filter: Both):** Tách bảng `fact_jobs` (`1`) và `bridge_job_skills` (`*`) giúp tránh hiện tượng nhân bản dòng (*double counting*) khi đếm tổng số tin tuyển dụng, đồng thời hỗ trợ lọc ngược từ 1 kỹ năng bất kỳ sang Vị trí, Cấp bậc và Tỉnh/Thành.

## Cách mở báo cáo
1. Cài **Power BI Desktop** (miễn phí trên Windows / Microsoft Store).
2. Tải và mở trực tiếp file [`haidoit_skill_market.pbix`](haidoit_skill_market.pbix) — dữ liệu đã được nhúng sẵn ở chế độ **Import Mode** nên có thể lọc và tương tác ngay mà không cần kết nối DB.
