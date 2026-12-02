# Implementation Plan: #119 (#200–#202)

**Date**: 2026-12-02 | **Spec**: [spec.md](spec.md)

## Files

```text
web/lib/haido-keys.ts                         # Khóa haido:cv-gaps, readGapDecisions, writeGapDecisions
web/lib/profile-store.ts                      # getGapSnapshot, saveGapDecisions; clearAllProfileData xóa cả câu trả lời
web/lib/cv-plan-export.ts                     # Mới: buildCvPlanText, cvPlanFileName
web/app/components/advisor/cv-advisor-form.tsx # Trả lời mọi kỹ năng, không chọn sẵn, đọc/ghi qua store, khung bổ sung CV độc lập, tải tệp
web/app/components/advisor/learning-path-screen.tsx # Truyền lộ trình đang hiện cho form
web/tests/cv-gap-triage.test.tsx              # Mới
web/tests/cv-plan-export.test.ts              # Mới
web/tests/advisor-cv-roadmap.test.tsx         # Đổi nhãn nút
web/tests/ad23-haido-keys.test.ts             # Danh sách khóa có thêm haido:cv-gaps
```

Spec cũ có file bị đụng: #205 (`haido-keys.ts`: thêm một khóa), #206 (`profile-store.ts`), `cv-advisor-roadmap` và #217 (màn `/co-van`).
