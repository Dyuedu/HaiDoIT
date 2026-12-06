# Research: Đọc tin dán bằng model

Theo `CLAUDE.md`: xem repo public trước khi làm. Đã xem hai nguồn; link kèm commit đã dùng để đọc (2026-12-06).

## 1. anthropics/anthropic-sdk-python (commit `002aeffc6647e6980d34c7107f71862017fd30ff`)

- `src/anthropic/types/output_config_param.py` và `json_output_format_param.py`: `output_config` có cả `effort` lẫn `format`, và `format = {type: "json_schema", schema: {...}}`. **Lấy**: đúng hình tham số này trong `gate.py` (xác nhận rằng hai khóa đi cùng nhau được; chưa gọi thật). **Không lấy**: SDK; cổng của dự án đã là một client httpx duy nhất (AD-9, #350), thêm SDK là thêm đường gọi thứ hai.

## 2. anthropics/claude-cookbooks (commit `8ad5de647d4f0f50c95d74aabc8aa20a3f70cdd3`)

- `capabilities/content_moderation/pipeline.py` (đã đọc): bước biên dịch chính sách ghi "enforced via structured outputs", ép đầu ra thành một đối tượng JSON với đúng các khóa nêu trong prompt, rồi xử lý tiếp ở phía mã. **Lấy**: dùng structured outputs để ép hình đầu ra và coi đầu ra là thứ phải kiểm ở máy chủ. **Không lấy**: ví dụ này không nói gì về chống injection, nên phần phân cách chữ dán là thiết kế riêng của dự án: hai dòng `BEGIN-<mã>` và `END-<mã>` với mã ngẫu nhiên mỗi lần gọi (một thẻ cố định như `<document>` có thể bị chữ dán tự đóng rồi chèn chỉ thị).

## 3. protectai/rebuff (commit `4d2fe064abf164e7381556d23e48e210080f8afa`)

- README nêu nhiều lớp chống prompt injection: heuristic, kiểm bằng một LLM riêng, kho vector các tấn công cũ, và **canary word** thả vào prompt để biết khi nào model làm lộ prompt. **Lấy**: ý nhiều lớp và thử bằng bộ ca đối kháng (`tests/fixtures/posting_injection.json`: 21 ca giả). **Không lấy**: lớp phát hiện bằng model thứ hai (thêm một lần gọi model, tốn thêm thời gian và tiền trong ngân sách 15 giây của #238) , kho vector và canary (không có prompt bí mật đáng giữ: kết quả bị kiểm hình nên một câu trả lời in prompt đằng nào cũng bị 502).

## Kết luận thiết kế

Phòng thủ nằm ở phía máy chủ chứ không dựa vào lời dặn trong prompt: (1) schema và kiểm hình chặt, (2) mọi chuỗi trích dẫn phải có trong chữ dán, (3) số phải truy được tới chữ số, (4) kỹ năng phải có trong chữ, (5) trường dấu vết do máy chủ điền. Lời dặn trong system prompt chỉ là lớp thêm.
