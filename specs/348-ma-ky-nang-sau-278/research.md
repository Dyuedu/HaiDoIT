# Research: tiếp #278, bảng kỹ năng có bí danh và danh sách loại trừ (#348)

Ngày 10/12/2026. Cách làm đã nghiên cứu ở #278 (`specs/278-ma-ky-nang-thuong-gap/research.md`); #348 dùng lại nguyên.

- #278 đóng góp: định dạng `skills_seed.json` (mã, tên Anh/Việt, bí danh, `scan_skip`), `skills_excluded.json` (khóa, cách viết, lý do, số tin), `tools/vocab/skill_gaps.py` và `--after`, quy trình "đề xuất, người duyệt, áp dụng".
- Repo public tham khảo: `workforce-data-initiative/skills-ml` (https://github.com/workforce-data-initiative/skills-ml) và `nestauk/ojd_daps_skills` (https://github.com/nestauk/ojd_daps_skills): bảng tra phẳng "nhãn đã chuẩn hóa → mã", nhãn phụ (altLabels của ESCO, https://esco.ec.europa.eu/) là nhiều dòng cùng mã. Lấy: một mã nhiều cách viết. Không lấy: khớp mờ bằng vector (đổi kết quả theo mô hình, trái AD-9).
- Ý mới của #348: gộp công cụ cùng nhóm việc (`miro`, `balsamiq`, `axure` vào `wireframing`) giống cách ESCO nhóm công cụ dưới một kỹ năng; không lấy nhóm rộng hơn vì người duyệt chỉ duyệt ba thẻ này.
