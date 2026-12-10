# Research: chữ đứng riêng mơ hồ trong bộ quét kỹ năng (#340)

Ngày 10/12/2026. Câu hỏi: dự án mở xử lý chữ chung ("lãnh đạo", "management") trong bộ quét kỹ năng thế nào.

- Repo này đã có cơ chế `scan_skip` từ #278: khóa tra được thẻ của site nhưng không quét trong JD (xem `specs/278-ma-ky-nang-thuong-gap/research.md`, dựa trên `workforce-data-initiative/skills-ml` và `nestauk/ojd_daps_skills`: bảng tra phẳng, bảng viết tay đứng trên phần tự động). #340 dùng lại đúng cơ chế đó, không thêm cơ chế mới.
- ESCO (https://esco.ec.europa.eu/en/classification/skill_en) có kỹ năng "lead a team" với nhãn phụ dài ("lead and manage a team"), không dùng một chữ "leadership" đứng riêng; cách đặt bí danh bằng cụm đầy đủ ("kỹ năng lãnh đạo", "lãnh đạo nhóm") là cùng hướng. Không lấy cả khung ESCO (chỉ cần đổi bí danh, AC4 của #278: ánh xạ không gọi mô hình).
- Không lấy: lọc theo ngữ cảnh bằng mô hình ngôn ngữ (trái AD-9).
