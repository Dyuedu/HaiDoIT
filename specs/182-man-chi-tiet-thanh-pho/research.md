# Research: màn chi tiết thành phố (#182)

Ngày 04/12/2026.

## w3c/aria-practices

- Link: https://github.com/w3c/aria-practices/blob/f14b2490a6728cda85fd7feafbd148b3c3eaf038/content/patterns/landmarks/examples/region.html
- Lấy: mẫu landmark `region`: một khối nội dung có tiêu đề riêng là vùng có tên bằng `aria-labelledby` trỏ vào tiêu đề (`section[aria-labelledby]`), không cần `role="dialog"`. Panel chi tiết đứng cạnh bản đồ nên là vùng chứ không phải hộp thoại: bản đồ vẫn dùng được khi panel mở, không bẫy focus.
- Không lấy: không dùng `role="dialog"` hay `aria-modal` (khóa phần còn lại của màn, người dùng không so được hai nơi); ví dụ này không nói gì về chuyển focus nên phần focus (tiêu đề `tabIndex=-1`, Esc, trả focus về nút mở) làm theo quy ước của repo (`retry` của `map-screen.tsx`).

## Trong repo

- `map-screen.tsx` (#46, #316): số hiệu lượt gọi và `AbortController` để bỏ response muộn; panel bên phải.
- `share-line-button.tsx`, `map-3d.tsx`: nhãn mẫu nhỏ và cột mờ; chi tiết dùng lại cùng câu chữ.
- `web/lib/city-detail.ts` (#180): kiểu, bộ kiểm, `fetchCityDetail`, `roleProfileHref`, `workModelStated`.
