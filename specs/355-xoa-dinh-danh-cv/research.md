# Research: #355

### microsoft/presidio — các recognizer theo mẫu

- **Link**: https://github.com/microsoft/presidio/tree/ab2dd2af2efca2b49a5025e4e04d741840ff7d57/presidio-analyzer/presidio_analyzer/predefined_recognizers/generic (`email_recognizer.py`, `url_recognizer.py`, `phone_recognizer.py`)
- **Cách làm**: Mỗi loại định danh một recognizer: regex cho email và URL, `phonenumbers` cho số điện thoại, từ ngữ cảnh ("email", "phone", "linkedin") để tăng độ tin; anonymizer thay bằng nhãn loại.
- **Lấy gì**: Tách theo loại, thay bằng nhãn loại (`[EMAIL]`…), dùng nhãn ngữ cảnh đầu dòng ("Họ tên:", "Address:") để bắt giá trị không có mẫu cố định.
- **Không lấy**: Cả Presidio (kéo theo spaCy và mô hình NER vài trăm MB, không có mô hình tiếng Việt sẵn) và `phonenumbers` (thêm dependency). Regex số điện thoại tự viết: bắt đầu bằng `+`, `(` hoặc `0`, 9–15 chữ số, không cắt mốc thời gian có `/`.
