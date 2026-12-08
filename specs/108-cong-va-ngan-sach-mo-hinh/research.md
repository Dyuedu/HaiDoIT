# Tham khảo

- [Quyết định NFR-15](https://github.com/Dyuedu/HaiDoIT/blob/main/docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md) dùng Haiku và mốc 5–10 USD/tháng. Chặn chi phí đồng thời bằng giữ chỗ trong PostgreSQL, không ghi nội dung.

## Đợt 2026-12-08 (bộ thử injection, kiểm chữ đầu ra)

- [guardrails-ai/guardrails @06d0ff2](https://github.com/guardrails-ai/guardrails/tree/06d0ff2c5f9bcb493d976b76f885e37e41ce845d): kiểm đầu ra theo schema rồi chọn hành động khi sai (`reask`, `fix`, `filter`, `exception`). Lấy: hành động "exception" (bỏ cả câu trả lời). Không lấy: `fix`/`reask` vì AC2 cấm vá và mỗi lần hỏi lại tốn ngân sách; không thêm thư viện, Pydantic strict đã đủ.
- [NVIDIA/NeMo-Guardrails @721702d](https://github.com/NVIDIA/NeMo-Guardrails/tree/721702ddf0bd01572911e924dd5681910e972a3f): rail đầu ra kiểm chữ model trước khi tới người dùng. Lấy: ý tưởng kiểm đầu ra tất định sau lần gọi. Không lấy: rail gọi thêm một lần mô hình để tự kiểm (trái AC1: chỉ ba chỗ gọi).
- [protectai/rebuff @4d2fe06](https://github.com/protectai/rebuff/tree/4d2fe064abf164e7381556d23e48e210080f8afa): phát hiện rò prompt bằng chuỗi canary trong prompt. Lấy: kiểm mảnh prompt cố định xuất hiện trong đầu ra (`_PROMPT_ECHO`). Không lấy: canary ngẫu nhiên và kho vector, quá nặng cho một đường đồng bộ.
- Trong repo: `tests/fixtures/posting_injection.json` (#232) là khuôn cho `cv_injection.json`; `haido_core/vocab/prepared_text.py` (#132, #138) là luật chữ số dùng lại.
