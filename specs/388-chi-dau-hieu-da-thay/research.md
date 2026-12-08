# Research: #388

| Repo (commit) | Lấy | Không lấy, vì sao |
|---|---|---|
| [alphagov/govuk-frontend@619e167](https://github.com/alphagov/govuk-frontend/tree/619e1675e6fa63702798c5a3c87aae0fbe39ce68/packages/govuk-frontend/src/govuk/components) (GOV.UK Design System, component `details` và `summary-list`) | Dùng `<details>/<summary>` gốc của HTML cho phần ít quan trọng (bàn phím và trình đọc màn hình có sẵn, không cần JS); một dòng tóm tắt rồi mở ra danh sách. | Không lấy CSS hay macro Nunjucks của GOV.UK: dùng token sẵn có của Hải Đồ (`border-border-row`, `text-text-secondary`). |

Kết luận: phần đã có trong repo (thứ tự `match.skills` của #230, `market` của #125, `warnings` của #126) đủ dữ kiện; lát này chỉ thêm cờ phía máy chủ và cách trình bày phía web.
