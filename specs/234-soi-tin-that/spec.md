# Feature Specification: Soi tin dán có số thật (đã có, còn thiếu, đặt đầu CV)

**Feature Branch**: `gh-234-soi-tin-that`

**Created**: 2026-12-05

**Status**: Implemented, chờ merge (lát 1 của story #124). Đợt 2026-12-07 (#115, review fixes): #115 sửa 5 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 5 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 5 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/openapi.json`, `haido_api/posting_match.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issues [#234](https://github.com/Dyuedu/HaiDoIT/issues/234) (Mark pasted skills as had or lacked) và [#235](https://github.com/Dyuedu/HaiDoIT/issues/235) (List the matched skills to put first in the CV), cùng phần mức khớp của AC2 trong [#139](https://github.com/Dyuedu/HaiDoIT/issues/139). Phục vụ story #124 (Soi tin).

**Hợp đồng không đổi.** #230 đã chốt hình `PostingCheckData` và `PostingMatch` (`specs/230-hinh-soi-tin/`). Đợt này chỉ làm `StatMarket.posting_check` có số thật: lấy `skill_rates` của cùng ô (cùng snapshot, θ, nguồn) rồi đưa qua `haido_api.posting_match.build_match`, cùng hàm với bản giả. `market` và `warnings` vẫn `not_ready` (#125, #126).

## User Scenarios & Testing

### User Story 1 - Kỹ năng trong tin: đã có hay còn thiếu (#234, Priority: P1)

**Acceptance Scenarios**:

1. **Given** hồ sơ đã lưu `java, git` và tin nêu `java, sql, git, docker`, **When** `GET /api/v1/posting-check` đọc nguồn `stat`, **Then** `java` và `git` có `have = true`, `sql` và `docker` có `have = false`; kỹ năng của hồ sơ mà tin không nêu không xuất hiện (AC1 của #234).
2. **Given** không có hồ sơ, **Then** mọi `have` là `null`, `match.level` là `null`, `has_profile = false`.
3. **Given** ô có `java` 0.6, `sql` 0.2, `git` 0.05 và θ `theta-1`, **Then** nhóm là `core`, `common`, `specific`; `meta.thresholds.theta_version` là phiên bản của snapshot (AC2 của #234).
4. **Given** kỹ năng của tin không có dòng trong ô, **Then** nhóm `specific`, tỷ lệ 0, `display = shown`.
5. **Given** ô dưới ngưỡng 30 tin, kể cả sau khi quay về, **Then** `match.status = not_enough_data`, không nhóm, `rate` là `null_data`, `level` null.
6. **Given** cấp không có ô (hoặc ô `n = 0`, hoặc `unknown`), **Then** quay về ô mọi cấp của vai trò, `cell_id` là ô đó và `meta.cells[cell_id].fallback_label` giải thích.
7. **Given** vai trò không có ô nào, **Then** 404 `unknown_cell`, không bao giờ 500 và không 503.
8. **Given** một snapshot, **Then** `meta.snapshot_date`, `meta.thresholds`, `meta.cells[cell_id].n` lấy từ cùng snapshot với `skill-rates`.

### User Story 2 - Danh sách đặt đầu CV (#235, Priority: P1)

1. **Given** hồ sơ `python, git, java, rest_api` và tin nêu `java, sql, git, docker`, **Then** `match.cv_first = ["java", "git"]`: đúng các kỹ năng vừa đã lưu vừa được tin nêu, theo thứ tự của `skills` (nhóm, rồi tỷ lệ giảm dần, rồi mã) (AC1 của #235).
2. **Given** không có hồ sơ, **Then** `cv_first` rỗng.

### User Story 3 - Cùng đáp án với bản giả (FR-28, Priority: P2)

1. **Given** cùng tỷ lệ, **Then** bản `stat` và bản giả cho cùng `status`, nhóm và cờ `have` của từng kỹ năng, `groups`, `level`, `cv_first`, `config_version`. Cả hai gọi chung `build_match`, nên quy ước nhóm không có khác biệt (cập nhật dòng "#234 theo cùng hoặc ghi lại khác biệt" ở `posting_match.py`).
2. **Given** trọng số 3/2/1 của `config/rules.toml` `[posting_match]`, **Then** bản `stat` dùng đúng trọng số và `config_version` của cấu hình, không viết cứng.

### User Story 4 - Cổng tất định phủ mức khớp (#139 AC2, phần mức khớp, Priority: P2)

1. **Given** `build_match` chạy hai lần trên cùng đầu vào, và trên đầu vào có `posting_skills` và `have` xếp thứ tự khác, **When** cổng FR-22 chạy, **Then** kết quả giống hệt (`level`, `groups`, `skills`, `cv_first`) ở `PYTHONHASHSEED` 0 và 1; khác thì FAIL.
2. **Given** `tools/gates/deferred.json`, **Then** mục `FR-22` chỉ còn tín hiệu và câu Insights, hạn 2026-12-13. AC2 của #139 chưa tick.

## Edge Cases

- Mã kỹ năng trùng trong tin: `build_match` bỏ trùng, giữ thứ tự xuất hiện đầu.
- Kỹ năng ngoài bộ từ vựng: route trả 422 trước khi tới nguồn (không đổi).
- `CheckUnavailable` và xử lý 503 của route giữ nguyên cho nguồn chưa nối số; `StatMarket` không ném nữa. Prod vẫn `HAIDO_MARKET_SOURCE_POSTING_CHECK: stat`.

## Requirements

- **FR-001**: `StatMarket.posting_check(role, level, have, skills, facts)` trả `Envelope[PostingCheckData]` với `meta` của `skill_rates` cùng ô.
- **FR-002**: Cấp không có ô quay về mọi cấp (phép 2) kèm `fallback_label` cùng chữ với bản giả khi chính `StatMarket` quay về; vai trò không có ô: `UnknownCell`.
- **FR-003**: Không đổi schema, fixture, web.

## Đợt review (2026-12-05)

- Cấp không có ô: soi tin dùng đúng ô và nhãn quay về của `skill-rates` (`CellSelector`), giống màn hồ sơ kỹ năng. Bản giả vẫn dùng câu "Chưa có số riêng cho … ở cấp bậc này…". Câu chữ của hai nguồn khác nhau, nhưng ô và số giống nhau.
- Kỹ năng của tin nằm dưới θ_common trong ô vẫn ở nhóm `specific`, với **tỷ lệ thật của ô** (`raw_rates`), không phải 0. Chỉ kỹ năng không có dòng nào trong ô mới là 0.
- Giới hạn đã biết: nếu mọi dòng của ô đủ mẫu đều dưới θ_common thì `rows` rỗng, và trạng thái là `not_enough_data`. Trường hợp này gần như không xảy ra, vì ô đủ mẫu luôn có kỹ năng vượt θ_common. Không sửa trong đợt này.

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/posting_match.py` (thêm `build_market`; `build_match` không đổi), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#124 AC4): ghép vào màn Soi tin; `warnings` của `posting-check` dựng bằng `posting_warnings.build_warnings` ở cả nguồn giả và `stat`; mục chờ "đang hoàn thiện" bỏ khỏi `posting-view.ts`. Xem `specs/124-soi-tin-chi-xem-so-sanh/`.

- Đợt 2026-12-08 (#387, #388, #389): route `posting-check` gắn `next_steps` và `summary` sau khi nguồn trả (#387, #389), nên nguồn `stat` cũng có mà không sửa `stat_market.py`.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3). Câu "`market` vẫn `not_ready`" của đợt #234 chỉ còn đúng với snapshot tính trước 0018 (test `test_gh234_market_va_warnings_van_not_ready` không có hàng phân bố nên vẫn xanh); AC của #234 (mục `match`) không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
