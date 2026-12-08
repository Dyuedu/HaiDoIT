# Dữ liệu

haido.extract_usage giữ kênh gọi, model, prompt, vocab, ngày chi phí, số token và đơn vị chi phí. Không chứa văn bản.

## Đợt 2026-12-08

Không đổi bảng, cột hay revision Alembic. Chỉ đổi hình response: `PostingReadData` thêm `input_tokens`, `output_tokens` (số nguyên không âm hoặc `null`); `ExtractTrace` thêm `vocab_version`, `input_tokens`, `output_tokens`. `haido.extract_usage` vẫn nhận token như cũ qua `complete_usage`.
