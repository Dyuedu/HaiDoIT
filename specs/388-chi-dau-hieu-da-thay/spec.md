# Feature Specification: Chỉ dấu hiệu đã tìm thấy đứng đầu (#388)

**Feature Branch**: `main` (làm thẳng trên main, không commit)

**Created**: 2026-12-08

**Status**: Implemented (chưa commit) Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#388](https://github.com/Dyuedu/HaiDoIT/issues/388) — Show only the warning signs that were found. Phục vụ story #124 (Soi tin).

## Bối cảnh

Mục "Dấu hiệu cần kiểm" (#126) liệt kê bốn chi tiết thường có trước, rồi các dấu hiệu. Lát này chỉ đổi cách trình bày ở web (`web/lib/posting-signals.ts`, `web/app/components/soi-tin/warning-checklist.tsx`); trạng thái của từng mục vẫn là của máy chủ (`haido_api/posting_warnings.py`), không đổi API.

## User Scenarios & Testing

### User Story 1 - Thấy ngay điều cần kiểm (Priority: P1)

**Acceptance Scenarios** (mỗi AC của #388 một scenario):

1. **AC1** — **Given** `warnings` `ready` có dấu hiệu `triggered`, **When** màn hiện, **Then** khối "Dấu hiệu cần tự kiểm" đứng đầu mục, mỗi dấu hiệu kích hoạt là một thẻ kèm trích dẫn nguyên văn của bước một.
2. **AC2** — **Given** checklist có mục `present = true`, **Then** các mục đó gộp một dòng mở ra được ("Tin có: lương bằng số, mô tả công việc, ..."), bên trong vẫn có sự kiện và "Tự kiểm lại." của từng mục; mục `false` hoặc `null` vẫn liệt kê từng dòng.
3. **AC3** — **Given** dấu hiệu `not_triggered` hoặc `not_evaluable` (kể cả D4 `not_in_data`), **Then** chúng gộp một dòng `<details>` đóng sẵn, mở ra thấy từng dấu hiệu kèm một câu ("Không kích hoạt." hoặc lý do chưa đánh giá được).
4. **AC4** — **Then** không câu nào chứa "lừa đảo", "tin giả", "tin ma"; câu không có chữ số (DEC-6); cùng một tin cho cùng bản nhìn và cùng HTML.

### Edge Cases

- Không dấu hiệu nào kích hoạt: câu "Trong các dấu hiệu đánh giá được, chưa có dấu hiệu nào cần tự kiểm." rồi dòng gộp.
- Cả bảy kích hoạt: không có dòng gộp. Không mục checklist nào có: không có dòng "Tin có".

### Quan hệ với #126

AC1 và AC5 của #126 vẫn đúng: mỗi mục checklist vẫn được đánh dấu Có / Không có / Chưa rõ (mục có nằm trong dòng gộp, mở ra thấy dấu "Có", sự kiện và "Tự kiểm lại."). Thay đổi ở #126: `WarningView.unrated` thay bằng `others` (gồm cả `not_triggered`), thêm `missing`, `present`.

## Requirements

- **FR-001**: Web chia nhóm chỉ theo cờ `status` và `present` của máy chủ (AD-22), không tự so.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
