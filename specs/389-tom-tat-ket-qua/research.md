# Research: #389

| Repo (commit) | Lấy | Không lấy, vì sao |
|---|---|---|
| [alphagov/govuk-frontend@619e167](https://github.com/alphagov/govuk-frontend/tree/619e1675e6fa63702798c5a3c87aae0fbe39ce68/packages/govuk-frontend/src/govuk/components) (component `summary-list`, `panel`) | Khối tóm tắt dạng cặp nhãn – giá trị ngắn ở đầu trang kết quả; mỗi dòng một ý, giá trị là phần nổi bật. | Không lấy component nguyên bản; dùng `dl` và token sẵn có (`bg-inset`, `border-border-row`, `text-amber` cho dấu hiệu). Không đưa câu khuyên hành động như mẫu "What happens next" (Soi tin không khuyên nộp). |

Kết luận: phần đã có trong repo (thứ tự `match.skills` của #230, `market` của #125, `warnings` của #126) đủ dữ kiện; lát này chỉ thêm cờ phía máy chủ và cách trình bày phía web.
