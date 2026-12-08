# Feature Specification: Gửi lộ trình cho bạn

**Created**: 2026-12-02
**Status**: Xong (chờ review): #225, #226, #227, #228, #229. AC2 "kể cả trên điện thoại" mới kiểm bằng test jsdom, chưa thử trên máy thật.
**Input**: GitHub issue [#123](https://github.com/Dyuedu/HaiDoIT/issues/123) — [US-C3] Send my path to a friend; task #225–#229.

## Bối cảnh

Commit `f57a560` (2026-12-02) thêm link chia sẻ. Nghiệm thu cùng ngày thấy lỗi trái AC3: đang có câu hỏi "dùng kỹ năng từ link hay giữ của tôi" mà người nhận tick một kỹ năng thì danh sách của link bị lưu đè lên kỹ năng của họ.

## User Scenarios & Testing

### Kịch bản 1 - Link chỉ mang vai trò, cấp, mã kỹ năng (AC1, #225)

1. **When** bấm "Sao chép link lộ trình", **Then** link là `/co-van?role=…&level=…&skills=…`, không tên, không gì của CV.
2. **Given** trình duyệt không cho chép (không có Clipboard API, bị từ chối, `execCommand` hỏng), **When** bấm, **Then** không báo "Đã sao chép link"; hiện thông báo và ô chữ chỉ đọc chứa link để tự chép. (2026-12-02)
3. **Given** đã chép, **When** đổi vai trò, cấp hay kỹ năng, **Then** nút trở về "Sao chép link lộ trình". (2026-12-02)

### Kịch bản 2 - Mở link (AC2, #226)

1. **Given** người nhận chưa lưu kỹ năng nào, **When** mở link, **Then** thấy đúng vai trò, cấp, kỹ năng đã tick; hồ sơ nhận luôn các giá trị đó; không hỏi.
2. **Given** kỹ năng đã lưu cùng tập với link, chỉ khác thứ tự, **Then** không hỏi.

### Kịch bản 3 - Hỏi trước khi thay (AC3, #227)

1. **Given** người nhận đã lưu Git, link có SQL, **When** tick Java trước khi trả lời, **Then** hồ sơ vẫn là `["git"]`; màn hiện tick Java trên bản chia sẻ.
2. **When** bấm "Giữ kỹ năng của tôi", **Then** hồ sơ vẫn là `["git"]`.
3. **When** (thay vì vậy) bấm "Dùng kỹ năng từ link", **Then** hồ sơ là `["sql", "java"]` (gồm cả tick đã làm trên bản chia sẻ).
4. **Given** đang chờ trả lời, **When** tải CV, **Then** kỹ năng CV gộp vào hồ sơ của chính người dùng.

### Kịch bản 4 - Mã lạ (AC4, #228)

1. **Given** link có mã không có trong bộ từ vựng, **Then** nạp các mã biết và báo một số mã không nạp được.

### Kịch bản 5 - Sau khi xóa dữ liệu

1. **Given** đang xem link chia sẻ, **When** xóa dữ liệu, **Then** không nhận lại kỹ năng của link vào hồ sơ vừa xóa.

Đợt 2026-12-08 (#326, #211): sửa `web/tests/advisor-compare-share.test.tsx`, `web/tests/cv-gap-triage.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi.
