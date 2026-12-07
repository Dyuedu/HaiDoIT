# TDD: #355

**Lệnh test**:

```
uv run pytest tests/core/test_gh355_redact_cv.py -q
cd web && npx vitest run tests/advisor-cv-roadmap.test.tsx
```

## Danh sách hành vi

1. Không còn email, số điện thoại, link, số giấy tờ, ngày sinh, địa chỉ, họ tên (CV tiếng Việt và tiếng Anh).
2. Giữ kỹ năng, mốc thời gian, số năm kinh nghiệm, tên công nghệ.
3. Trả nhãn và số lượng, không trả giá trị.
4. Văn bản tới cổng extract đã qua bước xóa; log không chứa giá trị; kỹ năng vẫn trích được khi rơi về dự phòng.
5. Câu đồng ý nêu Anthropic (Mỹ) và các loại thông tin bị xóa.

## RED — Đợt 1 (2026-12-02)

Dùng stub `redact_cv_text` trả nguyên văn để test chạy tới mức hành vi.

- Backend: **20 fail, 1 pass** (21 test). 12 giá trị CV tiếng Việt và 6 giá trị CV tiếng Anh còn trong văn bản; chưa có nhãn và số lượng; văn bản tới cổng extract còn định danh. Pass: test giữ kỹ năng (stub không xóa gì). Lần chạy đầu test cổng extract fail vì chính test dùng sai chữ ký `llm_caller` (`TypeError`, rơi về dự phòng); sửa test rồi chạy lại với stub, vẫn 20 fail / 1 pass.
- Web: **1 fail**. `expected 'Tôi đồng ý gửi nội dung CV để phân tí…' to match /Anthropic/`.

## GREEN — Đợt 1 (2026-12-02)

- `uv run pytest tests/core/test_gh355_redact_cv.py -q`: **21 passed in 0.28s**.
- `uv run pytest -q`: **1921 passed, 369 skipped, 1 warning in 97.27s (0:01:37)**.
- `cd web && npx vitest run`: **Test Files 41 passed (41) / Tests 545 passed (545)**. `tsc`, `eslint` sạch.
- Ruff: hai lần sửa theo ruff (`re.I` thành `re.IGNORECASE`, `str.split` thành list), sau đó All checks passed!. Cổng: 10 gates: 10 pass, 0 skipped (code not present yet), 0 failed.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`advisor-roadmap`, `extract/advisor.py`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.
