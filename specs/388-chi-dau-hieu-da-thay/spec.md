# Feature Specification: Chỉ dấu hiệu đã tìm thấy đứng đầu (#388)

**Feature Branch**: `main` (làm thẳng trên main, không commit)

**Created**: 2026-12-08

**Status**: Implemented (chưa commit)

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
