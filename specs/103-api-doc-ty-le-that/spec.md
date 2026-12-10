# Feature Specification: API đọc tỷ lệ kỹ năng thật

**Feature Branch**: `gh-151-ty-le-ky-nang-that`

**Created**: 2026-11-17

**Status**: Implemented, chờ merge. Cập nhật 2026-12-01 (#164): thêm kiểu làm việc (cột `work_model`, bốn số của `stat_cells` (NULL là chưa đo), migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005); hành vi và AC của issue này không đổi. Đợt 2026-12-07 (#115, review fixes): #115 sửa 3 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); đổi 1 file test riêng của issue này; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 4 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, web): #117 sửa 2 file web mà issue này từng đụng (chỉ thêm; chi tiết ở plan.md và tdd.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 5 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#103](https://github.com/Dyuedu/HaiDoIT/issues/103) — The API reads real skill rates. Phục vụ #111, #119, #121. Phần đọc `stat_skill_rates` nằm ở `specs/151-ty-le-ky-nang-that/`; issue này khóa hai ràng buộc của lớp đọc.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mọi response có số đều có meta, API không tổng hợp bảng tin (Priority: P1)

Người dùng không bao giờ thấy một con số không kèm ngày snapshot, nguồn, cỡ mẫu và nhãn quay về; và con số đó đến từ bảng `stat_*` do bước `aggregate` ghi, không từ một câu `GROUP BY` chạy trong request.

**Why this priority**: AC 1, 2 của #103 (FR-19, AD-7, AD-17).

**Independent Test**: `tests/api/test_ad17_meta_nguon_stat.py`, `tests/api/test_fr19_skill_rates_stat.py` (test AD-7), cổng AD-7.

**Acceptance Scenarios**:

1. **Given** nguồn `stat` cho mọi phép và một snapshot có số, **When** gọi `city-shares`, `skill-rates`, `newcomer-roles`, `skill-roles`, **Then** body là `{data, meta}` với `meta.snapshot_date` và `meta.cells` không rỗng. (AC 1)
2. **Given** nguồn `stat` và chưa có snapshot nào (từ 2026-11-25, #216, mọi route kể cả `learning-path` có số thật và nằm ở kịch bản 1), **When** gọi, **Then** trả lỗi chuẩn `{error}`, không có `data` và không có số. (AC 1)
3. **Given** một lần gọi `skill-rates` qua `StatMarket`, **When** ghi lại mọi câu SQL, **Then** chỉ đọc `stat_skill_rates` và `stat_cells`, không nhắc `job_*`, và không có `group by`, `avg(`, `count(`, `sum(`, `percentile`. (AC 2)
4. **Given** mã nguồn `haido_api/`, **When** chạy cổng AD-7, **Then** PASS. (AC 2)

### Edge Cases

- Mọi route có số với nguồn giả đã được `tests/api/test_ad17_routes.py::test_ad17_moi_route_tra_envelope` kiểm; test mới thêm nguồn `stat`.
- `SELECT DISTINCT seniority, n_scanned` trên `stat_skill_rates` để lấy `n_scanned` đã ghi là tra theo khóa trên bảng `stat_*`, không tổng hợp (AD-7 cấm `job_*`).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Mọi route trả số dưới `/api/v1` trả `Envelope` (`data` + `meta`) ở cả hai nguồn `fake` và `stat`.
- **FR-002**: Mã `haido_api/` chỉ đọc bảng `stat_*` và `snapshots`; không đọc, không tổng hợp `job_*` (AD-7).

## Success Criteria *(mandatory)*

- **SC-001**: `uv run pytest tests/api/test_ad17_meta_nguon_stat.py tests/api/test_fr19_skill_rates_stat.py -q` xanh; `check_gates.py --require AD-7` PASS.

## Assumptions

- Hai AC của #103 không đòi code mới ngoài `StatMarket.skill_rates` của #151; issue này thêm test khóa chúng. Kiểm tra bằng test chứ không bằng đọc mã.

Đợt 2026-12-08 (#326, #211): sửa `web/tests/fr19-skill-profile.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#387, #388, #389): sửa `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
