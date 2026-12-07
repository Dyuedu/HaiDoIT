# Research: nhận ra ngôn ngữ bắt buộc hay điểm cộng trong tin tuyển dụng (#115)

Tìm bằng `gh search repos` (từ khóa skill extraction, job posting, requirement), đọc mô tả và README (không đọc kỹ mã). Không có mã nào được chép.

## AnasAito/SkillNER, commit `e8cdbb6f591211bf5d0fe2c8a61ddb95526a78b3`

"A (smart) rule based NLP module to extract job skills from text": khớp cụm theo từ điển, không dùng mô hình sinh. Lấy: ý bộ nhận dạng theo luật và từ điển có thể tái lập được, hợp với bước `ingest` cần kết quả cố định theo phiên bản. Không lấy: từ điển kỹ năng (không có mức bắt buộc/điểm cộng, không có ngôn ngữ tự nhiên như tiếng Việt).

## kris927b/SkillSpan, commit `2ccf3de5b5af7a5409b8dd814fb1315dd6e0ae1b`

Bộ dữ liệu và mô hình gắn nhãn đoạn kỹ năng trong tin tuyển dụng, tách "skill" và "knowledge". Lấy: ý rằng nhãn cho tin tuyển dụng nên đo lại trên mẫu có người đọc (ta đo ở `tdd.md`). Không lấy: mô hình học máy, vì quyết định của `spec.md` là luật, không phụ thuộc #95; và vì không có nhãn bắt buộc/điểm cộng.

## 2dubs/Job-Skills-Extraction, commit `4b45df6eab25e471e902a68ff1e4a4ebe8527434`

Trích kỹ năng từ tin bằng từ điển và đếm tần suất. Lấy: đếm theo tin (mỗi tin một lần) chứ không theo lượt nhắc, như phép đếm cụm của ta. Không lấy: gộp mọi lượt nhắc, vì không tách "điểm cộng".

## Kết luận

Các repo công khai tìm được không phân biệt bắt buộc và điểm cộng, và không có luật cho tiếng Việt, tiếng Nhật. Luật tiêu đề gần nhất (`heading_keys`), dấu hiệu theo câu, phủ định và cue cho "Japanese" là của ta, dựng trên khuôn `classify.toml` của #164 và kiểm bằng bộ câu có nhãn (38 ca) cùng mẫu 50 tin thật. Không lấy cụm trơn "Japanese", "English" vì cho dương tính giả ("Japanese market", "English-speaking team").
