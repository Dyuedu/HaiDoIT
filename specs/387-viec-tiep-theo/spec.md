# Feature Specification: Kỹ năng còn thiếu thành việc tiếp theo (#387)

**Feature Branch**: `main` (làm thẳng trên main, không commit)

**Created**: 2026-12-08

**Status**: Implemented (chưa commit) Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#387](https://github.com/Dyuedu/HaiDoIT/issues/387) — Turn missing skills into next steps. Phục vụ story #124 (Soi tin).

## Bối cảnh

`match.skills` của `GET /api/v1/posting-check` đã theo thứ tự máy chủ chốt ở #230 (core, common, specific; trong nhóm tỷ lệ giảm dần, rồi mã) và có cờ `have`. Lát này thêm `data.next_steps`: mã các kỹ năng hồ sơ thiếu theo đúng thứ tự đó, tính ở máy chủ (`haido_api/posting_summary.py`) và gắn ở route sau khi nguồn trả, nên nguồn giả và nguồn `stat` cùng có mà không sửa `fake_market.py`, `stat_market.py`. Màn in mục "Kỹ năng còn thiếu", mỗi kỹ năng một link tới lộ trình học `/co-van?role=&level=&skill=` (#217, tham số `skill` của #153).

## User Scenarios & Testing

### User Story 1 - Biết học gì tiếp sau khi soi tin (Priority: P1)

Người đã lưu kỹ năng dán một tin, thấy các kỹ năng còn thiếu xếp theo mức thị trường cần, bấm vào một kỹ năng để mở lộ trình học.

**Acceptance Scenarios** (mỗi AC của #387 một scenario):

1. **AC1** — **Given** hồ sơ có `java,sql` và tin nêu tám kỹ năng, **When** gọi `posting-check`, **Then** `next_steps` là các kỹ năng `have = false`, core trước, rồi common, rồi specific, trong nhóm tỷ lệ của ô giảm dần (`spring_boot, git, docker, mysql, kafka, linux`).
2. **AC2** — **Given** `next_steps` có kỹ năng, **When** màn hiện mục "Kỹ năng còn thiếu", **Then** mỗi kỹ năng có link `/co-van?role=<role của tin>&level=<cấp đang xem>&skill=<mã>`.
3. **AC3** — **Given** không có kỹ năng đã lưu, **Then** `next_steps` rỗng và màn không có mục "Kỹ năng còn thiếu" (kể cả sau "Chỉ xem so sánh").
4. **AC4** — **Given** response, **Then** thứ tự là của máy chủ: schema từ chối `next_steps` sai thứ tự hay chứa kỹ năng đã có; web in đúng thứ tự `next_steps` (đảo mảng thì màn đảo theo), không sắp lại.

### Edge Cases

- Ô chưa đủ mẫu (`not_enough_data`): không có nhóm, thứ tự là thứ tự `match.skills` (mã); kỹ năng không có nhãn nhóm.
- Có hồ sơ mà không thiếu kỹ năng nào: `next_steps` rỗng, mục không hiện.
- Cấp `unknown`: link vẫn dùng `level=unknown` (trang lộ trình nhận mã này).

## Requirements

- **FR-001**: `data.next_steps` (list mã kỹ năng) do route gắn cho mọi nguồn; schema kiểm khớp `match`.
- **FR-002**: Web không sắp lại, chỉ tra tên, nhóm, tỷ lệ trong `match.skills` theo mã (AD-22).

## Success Criteria

- Test máy chủ và web của bốn AC xanh; `docs/api/openapi.json` và fixture web sinh lại.

## Assumptions

- Link mở lộ trình ở đúng kỹ năng nhờ tham số `skill` đã có của trang `/co-van`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
