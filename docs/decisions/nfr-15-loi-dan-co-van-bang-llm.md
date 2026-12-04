# Quyết định: cho LLM viết lời dẫn Cố vấn lúc người dùng gửi CV, dùng Claude Haiku 5.5 (đổi NFR-15)

**Trạng thái**: Đã chốt 2026-12-02 (lựa chọn 2). Người chốt: chủ repo, trong buổi nghiệm thu #350.
**Ngày**: 2026-12-02
**Liên quan**: #350 (AC4), `specs/cv-advisor-roadmap/spec.md` (Hướng B, 27/11/2026), `specs/350-cong-extract-duy-nhat/`.

## Bối cảnh

NFR-15 ([`epics.md`](https://github.com/Dyuedu/HaiDoIT/tree/archive/bmad/_bmad-output/planning-artifacts/epics.md), tag `archive/bmad`): trần chi phí vận hành sau bảo vệ dưới 5–10 USD/tháng; lúc người dùng dùng thật, LLM chỉ được gọi ở trích CV (FR-12) và trích tin dán (FR-26); lời dẫn Cố vấn viết sẵn.

Từ 27/11 (Hướng B), `POST /api/v1/advisor/roadmap` gửi CV qua cổng extract và để model viết luôn cấu trúc chặng, `blurb` từng kỹ năng và `advisor_summary`. Hành vi này trái NFR-15. #350 AC4 cho hai đường: lời dẫn là text soạn sẵn, hoặc nhóm ghi quyết định đổi NFR-15 kèm ước tính chi phí tháng. Ngày 2026-12-02 người dùng chọn giữ LLM viết lời dẫn, nên văn bản này là phần "ghi quyết định" cho nhóm duyệt.

## Đề xuất

Đổi NFR-15 thành: lúc người dùng dùng thật, LLM được gọi ở trích CV (FR-12), trích tin dán (FR-26) **và một lần gọi ở Cố vấn khi người dùng tải CV**; lần gọi đó vừa trích kỹ năng vừa viết lời dẫn và tóm tắt. Mọi lần gọi đi qua cổng `haido_core/extract/gate.py` (AD-9). Số liệu (`rate`, `group`, `n`) vẫn do server gắn, model không viết số. Khi không có khóa API hoặc model lỗi, rơi về lộ trình dựng từ dữ liệu thị trường với lời dẫn soạn sẵn.

## Ước tính chi phí tháng

Một lần gọi (prompt `advisor-v2`, `config/extract.toml`):

| Phần | Ước tính token |
|---|---|
| System prompt | ~350 |
| Bảng tỷ lệ kỹ năng JD (tối đa 60 dòng) | ~1.500 |
| Danh sách mã kỹ năng hợp lệ (tối đa 280 mã) | ~1.400 |
| Văn bản CV (cắt ở 12.000 ký tự) | ~3.000–5.000 |
| **Đầu vào** | **~6.000–8.000** |
| JSON trả về (3–8 chặng, ~20 kỹ năng, lời dẫn) + suy nghĩ ở `effort = low` | **~2.000–3.000 đầu ra** |

Giá theo bảng giá API của Anthropic (USD / 1 triệu token, tra ngày 2026-12-02): Claude Sonnet 5.5 $2 / $10, Claude Haiku 5.5 $0,10 / $0,50, Claude Opus 5.5 $4 / $20. Lấy cận trên 8.000 vào, 3.000 ra:

| Model | Mỗi lần gọi | 300 CV/tháng | 1.000 CV/tháng | 3.000 CV/tháng |
|---|---|---|---|---|
| `claude-sonnet-5-5` | ~$0,046 | ~$14 | ~$46 | ~$138 |
| `claude-haiku-5-5` (đã chọn) | ~$0,0023 | ~$0,7 | ~$2,3 | ~$7 |
| `claude-opus-5-5` | ~$0,092 | ~$28 | ~$92 | ~$276 |

Lưu ý:
- Số token là ước tính từ cấu trúc prompt, chưa đo trên request thật; tokenizer có thể lệch ±30% với văn bản tiếng Việt. Cần đo `usage` của 20–50 request thật trước khi chốt.
- Với Sonnet 5.5, chỉ khoảng 200 CV/tháng là đã chạm trần 10 USD của NFR-15, chưa tính VPS. Haiku 5.5 nằm trong trần tới vài nghìn CV/tháng.
- Trần lượt theo IP (`HAIDO_ADVISOR_RATE_LIMIT`, mặc định 20 lượt/60 giây) chặn một người gửi dồn, **không** chặn tổng chi phí tháng. Nếu nhóm chọn giữ LLM, nên thêm một trần ngân sách tháng (đếm lượt gọi hoặc đặt spend limit ở Anthropic Console).

## Các lựa chọn cho nhóm

1. **Giữ LLM viết lời dẫn, đổi NFR-15** như đề xuất, chọn model theo bảng trên, đặt trần ngân sách tháng.
2. **Giữ LLM nhưng dùng Haiku 5.5**: đổi `model` trong `config/extract.toml`, tăng `extract_config_version`, kiểm chất lượng lời dẫn trên vài CV mẫu.
3. **Không đổi NFR-15**: model chỉ trích kỹ năng, lời dẫn và tóm tắt lấy từ text soạn sẵn (`build_fallback_plan` đã có sẵn). Khi đó cập nhật `specs/cv-advisor-roadmap/spec.md` (bỏ phần Hướng B về `blurb`).

## Quyết định (2026-12-02)

Chọn **lựa chọn 2**. NFR-15 đổi thành: lúc người dùng dùng thật, LLM được gọi ở trích CV (FR-12), trích tin dán (FR-26) và một lần gọi ở Cố vấn khi người dùng tải CV. Lần gọi này vừa trích kỹ năng vừa viết lời dẫn và tóm tắt, chạy bằng `claude-haiku-5-5` qua cổng extract. Trần chi phí 5–10 USD/tháng giữ nguyên.

- `config/extract.toml`: `model = "claude-haiku-5-5"`, `extract_config_version = "2026-12-02.2"`.
- Ước tính: khoảng 0,0023 USD mỗi CV, khoảng 2,3 USD cho 1.000 CV/tháng.
- Văn bản CV gửi model đã được xóa họ tên, email, số điện thoại, địa chỉ, ngày sinh, số giấy tờ và link (#355).
- Việc còn lại (chưa làm): đo `usage` thật trên 20–50 CV, xem chất lượng lời dẫn trên vài CV mẫu, và đặt spend limit ở Anthropic Console để chặn chi phí tháng.
