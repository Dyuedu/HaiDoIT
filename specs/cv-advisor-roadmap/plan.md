# Implementation Plan: Cố vấn lộ trình roadmap.sh từ CV, Level, Vị trí & dữ liệu JD (Hướng B)

**Branch**: `gh-216-lo-trinh-that` | **Date**: 2026-11-27 | **Spec**: [spec.md](spec.md)

## Summary

Mở rộng chức năng **Cố vấn** (`/co-van`) để người dùng upload CV (PDF/DOCX, không file tạm), chọn **Vị trí** (`role`) và **Cấp bậc** (`level`), gửi qua backend FastAPI kết hợp thống kê kỹ năng từ các JD thật của nhà tuyển dụng (`MarketReadModel.skill_rates`) để LLM (hoặc bộ dự phòng tất định theo thị trường khi không có API key) dựng lộ trình từng chặng hiển thị trực tiếp lên sơ đồ `PathGraph` kiểu `roadmap.sh`.

## Technical Context

- **Backend**: Python 3.13, FastAPI 0.162, Pydantic 2.14, `pypdf` (đọc PDF trong RAM), `zipfile` + `xml.etree.ElementTree` (đọc DOCX trong RAM), `httpx` (gọi LLM qua HTTP: Anthropic / OpenAI / Gemini).
- **Frontend**: Next.js 16, React 19, Tailwind 4, TypeScript, tái sử dụng `PathGraph`, `PathNodeCard`, `SkillPanel` và `profile-store.ts`.
- **Constraints**:
  - `AD-1`: Hướng phụ thuộc một chiều (`web` → `haido_api` → `haido_core` → `domain`).
  - `AD-2`: Không thay đổi hay nhân bản 8 phép trong `haido_core/domain/REGISTRY.md`.
  - `AD-7`: Không truy vấn/tổng hợp bảng `job_*` trong `haido_api`; mọi tỷ lệ JD lấy qua `MarketReadModel.skill_rates`.
  - `AD-11`: CV xử lý 100% trong RAM (`haido_api/uploads.py`), không dùng `UploadFile`/`File`/`Form`/`request.form`/`tempfile`, không lưu hay log văn bản CV, không đặt tên biến trùng `bad_cols` của cổng `AD-11`.
  - `AD-17`: Response trả về `Envelope[AdvisorRoadmapData]`, khớp `docs/api/openapi.json` và allowlist `Ordinal`.
  - `AD-23`: `localStorage` chỉ truy cập qua `web/lib/haido-keys.ts`.
  - `FR-25/31/47`: Lọc câu chữ cấm khỏi phản hồi và code.

## Project Structure

```text
haido_core/extract/
├── __init__.py
├── cv_parser.py                  # mới: đọc PDF/DOCX trong BytesIO, phát hiện CV scan (< 30 ký tự)
└── advisor.py                    # mới: trích kỹ năng CV + gọi LLM (hoặc fallback) tạo lộ trình từ JD rates

haido_api/
├── uploads.py                    # mở rộng đọc thêm field chữ có giới hạn (role, level, consent, have)
├── errors.py                     # thêm handler UnreadableCvError -> 422 cv_unreadable, MissingConsentError -> 400
├── schemas/learning_path.py      # thêm AdvisorRoadmapData (bọc LearningPathData + cv_skills + summary + mode)
├── routes/market.py              # thêm POST /api/v1/advisor/roadmap -> Envelope[AdvisorRoadmapData]
└── main.py                       # không đổi hoặc giữ router market

web/
├── app/api/[...path]/route.ts    # thêm handler POST proxy multipart/JSON an toàn
├── app/co-van/page.tsx           # truyền initialLevel từ URL searchParams
├── lib/learning-path-view.ts     # bỏ khóa cứng entry; hỗ trợ level linh hoạt
├── lib/advisor-roadmap.ts        # mới: kiểu + hàm POST /api/v1/advisor/roadmap
└── app/components/advisor/
    ├── learning-path-screen.tsx  # thêm ô chọn Cấp bậc, form upload CV, progress steps, tóm tắt & PathGraph
    └── cv-advisor-form.tsx       # mới: dropzone PDF/DOCX, consent checkbox, tiến trình, tóm tắt khoảng trống

tests/
├── core/test_cv_parser.py        # mới (TDD)
├── core/test_advisor_llm.py      # mới (TDD)
└── api/test_advisor_roadmap.py   # mới (TDD)

web/tests/
└── advisor-cv-roadmap.test.tsx   # mới (TDD)
```

## Sửa sau (2026-12-04, #369)

`pyproject.toml` bỏ `_bmad-output` khỏi ruff exclude; `tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Xem `specs/369-gon-goc-repo/`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_routes.py` (thêm `/api/v1/language-shares` vào danh sách route và sửa cách lấy mẫu số theo kiểu số). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`): `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. Danh sách file và task không đổi. Số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
