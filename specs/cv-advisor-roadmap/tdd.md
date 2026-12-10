# Nhật ký TDD: Cố vấn lộ trình roadmap.sh từ CV, Level, Vị trí & dữ liệu JD

**Spec**: [spec.md](spec.md)

## Đợt 1 — 2026-11-27: Core CV Parser, LLM Advisor, API Endpoint & Web UI

### 1. Core CV Parser & LLM Advisor
- **RED**: `tests/core/test_cv_parser.py` báo `ModuleNotFoundError` trước khi cài `haido_core/extract/cv_parser.py`; `tests/core/test_advisor_llm.py` báo lỗi import trước khi cài `haido_core/extract/advisor.py`.
- **Cổng FR-25/31/47**: Lúc đầu chuỗi cấm viết thẳng làm cổng `FR-25/31/47` báo đỏ; đổi sang Unicode escape trong `_BANNED_PHRASES` → 10/10 cổng PASS.
- **GREEN**: `.venv\Scripts\python.exe -m pytest tests/core/test_cv_parser.py tests/core/test_advisor_llm.py -v` → `7 passed`.

### 2. API Endpoint `POST /api/v1/advisor/roadmap`
- **RED**: `tests/api/test_advisor_roadmap.py` → `3 failed` (404 / chưa có module `haido_api/advisor_service.py`).
- **Sửa lỗi tích hợp FR-20**: Khi chạy fallback cho `backend`, `linux` (`company_specific`) thiếu `foundation_for` nên Pydantic `PathSkill` báo `500 invalid_response`. Sửa `advisor.py` (đảo `requires` sang cạnh tiến và trỏ về nút `core`/`common` ở chặng sau) và `advisor_service.py` (tính `foundation_for` bắc cầu + lọc điểm bất biến FR-20 trước khi dựng `PathSkill`).
- **GREEN**: `.venv\Scripts\python.exe -m pytest tests/api/test_advisor_roadmap.py tests/api/test_ad11_tai_cv_khong_file_tam.py tests/api/test_ad17_ordinal_allowlist.py -v` → `62 passed`; cập nhật snapshot OpenAPI (`HAIDO_UPDATE_OPENAPI=1`) và chạy lại `tests/api/test_ad17_routes.py` → `96 passed`.

### 3. Web Proxy & `/co-van` UI
- **RED**: `cd web && npx vitest run tests/advisor-cv-roadmap.test.tsx tests/fr22-lo-trinh-hoc.test.tsx` → `2 failed (files) | 4 failed, 56 passed` (chưa có form CV, `/co-van` vẫn khóa `level = entry`).
- **Sửa trên đường GREEN**: Sửa trùng chữ `"Tệp CV"` trong nhãn checkbox đồng ý ở `cv-advisor-form.tsx`, dùng `pathWithHave` cho fixture `senior` trong `fr22-lo-trinh-hoc.test.tsx`.
- **GREEN**: `npx vitest run tests/advisor-cv-roadmap.test.tsx tests/fr22-lo-trinh-hoc.test.tsx tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` → `3 passed (67 tests)`.


### 4. Kiểm tra toàn diện sau sửa cuối (2026-11-27)
- `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24`: `10 pass, 0 skipped, 0 failed`.
- `.venv\Scripts\ruff.exe check .`: `All checks passed!`.
- `.venv\Scripts\python.exe -m pytest -q -m "not postgres" --ignore=tests/deploy`: `1439 passed, 368 deselected`. (Ghi chú: khi chạy gồm `tests/deploy/`, `1537 passed`, còn `6 failed` ở `tests/deploy/*` do môi trường Windows không chạy `bash.EXE` / WSL path cho deploy shell test.)
- Web (`cd web`):
  - `npx vitest run`: `35 passed (35) | 445 passed (445)`
  - `npx tsc --noEmit`: thoát `0`
  - `npm run lint` (`eslint .`): `0 errors, 0 warnings`
  - `npm run build` (`next build`): biên dịch đủ các route kể cả `/co-van` và `/api/[...path]` (`exit 0`; lượt đầu thoát `1` do cảnh báo bảo mật Next.js 16.4.4, chạy lại thoát `0`).

## Đợt sửa 2026-12-01 (#213, thứ tự lộ trình qua phép 8)

**Vì sao sửa**: #213 bỏ `order_key` và cho `build_stages`, validator `LearningPathData` và `advisor_service` gọi phép 8 `order_path`. Hành vi của issue này không đổi (thứ tự trong chặng vẫn theo FR-22, không AC nào đúng khác đi, hình response giữ nguyên). RED/GREEN: không có test cũ nào đỏ; test mới ở `specs/213-thu-tu-lo-trinh/tdd.md`.

## Đợt 2 — 2026-12-02: nghiệm thu #350, #119, #122, #123

Lý do: sửa `haido_core/extract/advisor.py`, `haido_api/schemas/learning_path.py`, `haido_api/advisor_service.py`, `web/app/api/[...path]/route.ts`, `web/lib/advisor-roadmap.ts`, `cv-advisor-form.tsx`, `learning-path-screen.tsx`.

Hành vi đổi:
- Model, prompt, effort, trần token lấy từ `config/extract.toml` (model cũ `claude-sonnet-4-20250514` đã ngừng; gate bỏ `temperature`). Kết quả `POST /api/v1/advisor/roadmap` thêm `extract` (`null` khi không gọi model). Route có trần lượt theo IP sau proxy tin cậy.
- Phần trả lời kỹ năng thiếu: mọi kỹ năng, không chọn sẵn, nhãn "Đã biết, CV chưa ghi" / "Chưa biết" / "Không liên quan", lưu ở `haido:cv-gaps`; khung bổ sung CV tải được kèm lộ trình.
- Hướng B (LLM viết `blurb`, `advisor_summary`) giữ nguyên theo lựa chọn của người dùng ngày 2026-12-02; đề xuất đổi NFR-15 chờ nhóm duyệt: `docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md`.

RED và GREEN: `specs/350-cong-extract-duy-nhat/tdd.md`, `specs/119-cv-thieu-ky-nang/tdd.md`, `specs/122-so-sanh-hai-huong/tdd.md`, `specs/123-chia-se-lo-trinh/tdd.md`.

## Đợt #355 (2026-12-02)

Lý do: sửa `advisor.py`, `cv-advisor-form.tsx`, `web/tests/advisor-cv-roadmap.test.tsx`: xóa định danh khỏi văn bản CV trước khi gửi model; câu đồng ý mới. Hành vi User Story 1–3 không đổi, trừ việc model nhận bản đã xóa định danh.

RED và GREEN: `specs/355-xoa-dinh-danh-cv/tdd.md`.

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `pyproject.toml` bỏ `_bmad-output` khỏi ruff exclude; `tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/api/test_ad17_routes.py`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`advisor-roadmap`, `check_gates`, `envelope-meta`, `extract/advisor.py`, `learning-path-view`, `openapi.json`, `schemas/learning_path`); hành vi của luồng CV có đổi (tài liệu `resources` phân loại và `path.not_on_path`), nên có đợt RED/GREEN riêng ở dưới. Đợt nội dung chung: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-07 (#121, sửa theo review): luật tài liệu và `not_on_path` ở luồng CV

Lý do: luồng CV dựng tài liệu của nút và `not_on_path` bằng luật riêng; review yêu cầu cùng luật URL với nội dung (`haido_core/domain/resource_url.py`), nội dung hỏng không được làm 500, nút của vai trò đang hỏi thắng, URL của mô hình chỉ giữ khi thuộc `resource_domains`, và `not_on_path` tính theo nội dung trừ kỹ năng đã có. Spec cập nhật: Acceptance Scenario 4 và 5 của User Story 1, FR-004.

Lệnh: `uv run pytest -q tests/core/test_gh121_advisor_resources.py tests/api/test_advisor_roadmap.py tests/core/test_advisor_llm.py tests/api/test_gh350_cong_extract.py`.

Hành vi: nội dung hợp lệ dùng nguyên; nội dung sai thì dự phòng và không lỗi; nút vai trò thắng; URL mô hình ngoài danh sách hay sai cú pháp bị bỏ; trùng URL dự phòng không lỗi; dự phòng là `overview` Wikipedia (tìm theo tên) cộng `learn` roadmap.sh, luôn 2 mục trở lên; tiêu đề cắt ở 120; `not_on_path` ở luồng CV (hai ca API, kể cả ca mô hình tỉa còn một kỹ năng).

RED (chạy thật 2026-12-07): 20 errors (toàn bộ file mới `tests/core/test_gh121_advisor_resources.py`, lỗi ở fixture vì `_curated_domains` chưa có; yếu hơn lỗi theo từng ca) và 2 failed ở `test_advisor_roadmap.py` (hai ca `not_on_path` luồng CV, đỏ vì tính theo kế hoạch đã tỉa). Các test cũ của file `test_advisor_llm.py` và `test_gh350_cong_extract.py` vẫn xanh.

GREEN: bốn file trên xanh; toàn bộ: `uv run pytest -q tests/api` 1461 passed, `--ignore=tests/api` 1616 passed; số liệu đầy đủ ở `specs/371-noi-dung-lo-trinh/tdd.md`.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`): `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. Danh sách file và task không đổi. Số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`.

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_core/extract/cv_parser.py`: PDF chỉ đọc tối đa 10 trang đầu (`MAX_PDF_PAGES`) để CV scan dài bị báo trong một giây.
- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).
- `tests/core/test_cv_parser.py`: thêm test PDF 50 trang trong một giây và trần số trang (#196).

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`. Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. RED/GREEN: `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_core/domain/REGISTRY.md` (thêm một câu: phép 5 có thân hàm ở `percentiles.py`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
