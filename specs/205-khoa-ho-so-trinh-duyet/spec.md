# Feature Specification: Khóa hồ sơ trình duyệt và danh sách kỹ năng mồi

**Feature Branch**: `gh-205-khoa-ho-so`

**Created**: 2026-11-11

**Status**: Implemented. Cập nhật 2026-11-13 theo #283: `skills_seed.json` có 225 mã (100 mã cũ giữ nguyên), `version` `seed-2026-11-13`, thêm `composites` và `scan_skip` cho bộ quét JD. Cập nhật 2026-11-23 theo #278: 265 mã (225 mã cũ giữ nguyên), `version` `seed-2026-11-23`. Mọi scenario của #205 vẫn đúng. Cập nhật 2026-12-02 theo #200: thêm khóa `haido:cv-gaps` vào danh sách khóa đóng (năm khóa). Đợt 2026-12-07 (#115, review fixes): #115 sửa 6 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 6 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, fixture web): #117 thêm bốn ca `skill-pairs` vào `tests/api/test_ad17_web_fixtures.py` (chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 7 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#205](https://github.com/Dyuedu/HaiDoIT/issues/205) — The browser profile keys and the skill-code format are agreed, with a seed skill list, because #111, #121, #122, #123, and #124 all read the profile. Phục vụ story #120.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Một danh sách khóa đóng cho cả web (Priority: P1)

Dev của #206–#211 và #111, #121–#124 đọc và ghi hồ sơ qua một module duy nhất, `web/lib/haido-keys.ts`. Không ai tự đặt khóa `localStorage`.

**Why this priority**: AC thứ nhất của #205. AD-23 ghi rõ rủi ro: ba người dùng ba khóa tự đặt, rồi "Xóa hồ sơ" bỏ sót khóa của hai người kia mà mọi test đơn lẻ vẫn xanh.

**Independent Test**: `web/tests/ad23-haido-keys.test.ts` kiểm danh sách khóa, đọc/ghi hồ sơ, xóa theo tiền tố, và trường hợp bộ nhớ bị chặn. Cổng AD-23 trong `tools/gates/check_gates.py` chặn `localStorage` ở file khác.

**Acceptance Scenarios**:

1. **Given** module khóa, **When** liệt kê `HAIDO_KEYS`, **Then** có đúng `haido:profile`, `haido:session`, `haido:eval`, cùng tiền tố `haido:`.
2. **Given** hồ sơ `{v:1, role, level, skills}`, **When** ghi rồi đọc lại, **Then** nhận đúng hồ sơ đó.
3. **Given** hồ sơ có mã sai định dạng, mã trùng hoặc hơn 200 mã, **When** ghi, **Then** mã sai và mã trùng bị bỏ, danh sách bị cắt ở 200.
4. **Given** giá trị lưu là JSON hỏng, sai `v` hoặc sai kiểu, **When** đọc, **Then** nhận hồ sơ rỗng, không ném lỗi.
5. **Given** có khóa `haido:*` ngoài danh sách và khóa của trang khác, **When** gọi `clearHaidoData()`, **Then** mọi khóa `haido:*` mất, khóa của trang khác còn.
6. **Given** trình duyệt ném lỗi khi chạm `localStorage`, **When** đọc, ghi hoặc xóa, **Then** module không ném lỗi ra ngoài.

---

### User Story 2 - Danh sách kỹ năng mồi có sẵn trước khi màn hình đọc hồ sơ (Priority: P1)

Web lấy được danh sách kỹ năng song ngữ qua `GET /api/v1/skills` để hiện tên kỹ năng đã tick và để #207 tìm kiếm.

**Why this priority**: AC thứ hai của #205. Bộ từ vựng v1 (#96) chưa xong, nhưng #206–#208 cần mã và tên ngay trong Sprint 2.

**Independent Test**: `tests/core/test_fr13_skill_seed.py` kiểm file mồi. `tests/api/test_fr13_skills_route.py` kiểm route.

**Acceptance Scenarios**:

1. **Given** file `haido_core/vocab/skills_seed.json`, **When** nạp, **Then** mọi mã đúng định dạng, không trùng, có tên tiếng Anh, tên tiếng Việt và nguồn.
2. **Given** mọi tên và bí danh sau chuẩn hóa, **When** so với nhau, **Then** không có từ nào trỏ tới hai mã.
3. **Given** từ tìm "học máy", **When** tra trong tên và bí danh, **Then** ra `machine_learning`.
4. **Given** web gọi `GET /api/v1/skills`, **When** API trả lời, **Then** body là `{data: {vocab_version, skills: [{code, name_en, name_vi, aliases}]}}` và không chứa con số nào.

---

### Edge Cases

- Trình duyệt chặn bộ nhớ (Safari tắt cookie, chế độ riêng tư): module trả hồ sơ rỗng và `writeProfile` trả `false`. Giữ tick cho phiên hiện tại là việc của #210.
- Hồ sơ phiên bản khác `1`: đọc ra rỗng. Khi đổi hình hồ sơ thì tăng `PROFILE_VERSION` và thêm bước chuyển đổi.
- Mã vai trò hoặc cấp bậc sai định dạng: đọc thành `null`, không làm mất phần còn lại của hồ sơ.
- Route danh sách kỹ năng không có số nên không dùng Envelope. Test AD-17 khai nó trong `NUMBERLESS_ROUTES` và kiểm response không có số.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Mọi khóa `localStorage` có tiền tố `haido:` và nằm trong `HAIDO_KEYS` của `web/lib/haido-keys.ts`.
- **FR-002**: `haido:profile` lưu JSON `{"v":1,"role":<mã>|null,"level":<mã>|null,"skills":[<mã kỹ năng>,…]}`.
- **FR-003**: `haido:session` lưu mã phiên ẩn danh (FR-17). `haido:eval` lưu `"1"` khi vào bằng link thử nghiệm (FR-41, FR-45).
- **FR-004**: Mã kỹ năng khớp `^[a-z0-9]+(_[a-z0-9]+)*$`, tối đa 40 ký tự. Hồ sơ tối đa 200 mã, không trùng.
- **FR-005**: `clearHaidoData()` xóa theo tiền tố `haido:`.
- **FR-006**: Không hàm nào của module ném lỗi khi bộ nhớ bị chặn.
- **FR-007**: `haido_core/vocab/skills_seed.json` là nguồn duy nhất của danh sách mồi. `load_seed_skills()` kiểm định dạng, tên, nguồn, thứ tự và bí danh không trùng.
- **FR-008**: `GET /api/v1/skills` trả danh sách mồi theo thứ tự mã, kèm `vocab_version`.

### Key Entities

- **Hồ sơ trình duyệt**: vai trò, cấp bậc, danh sách mã kỹ năng đã tick. Một khóa duy nhất, nên ba màn hình của #208 luôn đọc cùng một hồ sơ.
- **Kỹ năng mồi**: `code`, `name_en`, `name_vi`, `aliases`, `source`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `uv run pytest tests/core/test_fr13_skill_seed.py tests/api -q` xanh.
- **SC-002**: `cd web && npm test` xanh, có `tests/ad23-haido-keys.test.ts`.
- **SC-003**: Cổng AD-23 của `tools/gates/check_gates.py` là PASS.
- **SC-004**: `curl /api/v1/skills` trên máy và qua proxy `/api` của web trả 100 kỹ năng.

## Assumptions

- Mã vai trò là các mã trong `roles` của `config/rules.toml`. Mã cấp bậc là giá trị của `[labels.level]`. Module chỉ kiểm định dạng, không kiểm mã có trong danh sách: danh sách vai trò đổi theo config.
- #96 sẽ thay `skills_seed.json` bằng bộ từ vựng v1. Mã đã có giữ nguyên để hồ sơ đã lưu và link đã chia sẻ không hỏng.


## Cập nhật sau merge (2026-11-27): bổ sung khóa `haido:theme`

- `HAIDO_KEYS` bổ sung khóa thứ tư `theme: "haido:theme"` cho chế độ Sáng/Tối toàn hệ thống; `clearHaidoData()` vẫn xóa theo tiền tố `haido:` và dọn kèm cookie `haido_theme`. Chi tiết: [specs/ui-theme-mode/spec.md](../ui-theme-mode/spec.md).

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `posting-check`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
