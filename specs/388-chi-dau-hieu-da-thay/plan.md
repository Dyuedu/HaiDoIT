# Implementation Plan: Chỉ dấu hiệu đã tìm thấy đứng đầu (#388)

**Spec**: `specs/388-chi-dau-hieu-da-thay/spec.md`

## Summary

`buildWarningView` thêm `missing`, `present` (dòng gộp), `others` (dòng gộp, thay `unrated`); `WarningChecklist` đổi thứ tự (dấu hiệu trước, chi tiết sau) và dùng `<details>`.

## Files

- Code: `web/lib/posting-signals.ts`, `web/app/components/soi-tin/warning-checklist.tsx`.
- Test: `web/tests/gh387-gh388-gh389-soi-tin-result.test.tsx` (mới, khối "#388"), sửa `web/tests/fr31-gh126-warning-checklist.test.tsx` (`unrated` thành `others`).

Không đổi máy chủ, không đổi schema.
