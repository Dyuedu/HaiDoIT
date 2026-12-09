# Feature Specification: Tóm tắt ở đầu kết quả Soi tin (#389)

**Feature Branch**: `main` (làm thẳng trên main, không commit)

**Created**: 2026-12-08

**Status**: Implemented (chưa commit) Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/posting_distributions.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#389](https://github.com/Dyuedu/HaiDoIT/issues/389) — Summarise the result at the top. Phục vụ story #124 (Soi tin).

## Bối cảnh

Thêm `data.summary` vào `GET /api/v1/posting-check`, dựng bởi hàm thuần `haido_api/posting_summary.py` từ chính `match`, `market`, `warnings` và gắn ở route (mọi nguồn cùng có, không sửa `fake_market.py`, `stat_market.py`). Ngưỡng "mức đòi hỏi" ở bảng mới `[posting_summary]` của `config/rules.toml` (AD-10): một thước đã so (số năm, số kỹ năng) từ phân vị 75 trở lên là `higher`; mọi thước đã so từ 25 trở xuống là `lower`; ở giữa `similar`. Web in khối "Tóm tắt" bốn dòng (`web/lib/posting-summary-view.ts`, `web/app/components/soi-tin/result-summary.tsx`) làm khối đầu tiên của kết quả.

## User Scenarios & Testing

### User Story 1 - Hiểu kết quả trong một lần nhìn (Priority: P1)

**Acceptance Scenarios** (mỗi AC của #389 một scenario):

1. **AC1** — **Given** có hồ sơ, **When** kết quả hiện, **Then** khối đầu tiên "Tóm tắt" có bốn dòng: "Kỹ năng cốt lõi bạn có" (ô `core_had/core_total`, bằng `match.groups[core]`), "Mức đòi hỏi" so với tin tương tự, "Lương" so với khoảng giữa, "Dấu hiệu cần tự kiểm" (số dấu hiệu `triggered`). Không hồ sơ: dòng đầu là "Chưa có hồ sơ kỹ năng".
2. **AC2** — **Given** response, **Then** `summary.demand` và `summary.pay` là cờ của máy chủ: schema từ chối tóm tắt lệch với `match`/`market`/`warnings`; đổi phân vị trong `market` mà giữ cờ thì màn không đổi, đổi cờ thì màn đổi.
3. **AC3** — **Given** thước chưa đủ mẫu, `market` hoặc `warnings` `not_ready`, ô chưa chia nhóm, **Then** dòng tương ứng ghi "Chưa đủ dữ liệu để so", "Chưa có số để so" hoặc "Chưa có số", không đoán.
4. **AC4** — **Then** nhãn và câu không có chữ số, chữ số chỉ ở ô dữ liệu (cốt lõi có/tổng, số dấu hiệu) (DEC-6); không câu nào nói có nên nộp hay không.

### Edge Cases

- Không hồ sơ: theo #124 AC4, khối tóm tắt hiện cùng phần so sánh và dấu hiệu, tức sau khi bấm "Chỉ xem so sánh" (trước đó màn chỉ có khung ba lựa chọn và danh sách kỹ năng).
- Tin không ghi số năm: chỉ dùng số kỹ năng. Không thước nào so được: `not_enough_data`.
- Lương `not_stated` / `not_numeric`: ghi đúng sự thật, không phải cảnh báo; dòng mức đòi hỏi và lương luôn trung tính (#125), chỉ dòng dấu hiệu có màu nhấn khi có dấu hiệu.

## Requirements

- **FR-001**: `data.summary` do route gắn cho mọi nguồn; `core_had`, `core_total`, `signs_triggered` là `Ordinal` chép từ chính response.
- **FR-002**: Ngưỡng đọc từ `config/rules.toml` (`demand_high_percentile = 75`, `demand_low_percentile = 25`), thiếu hay sai là `ConfigError`; `summary.config_version` ghi phiên bản.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
