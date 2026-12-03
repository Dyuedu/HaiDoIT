# Implementation Plan: #122 (#220–#224)

**Date**: 2026-12-02 | **Spec**: [spec.md](spec.md)

```text
web/lib/learning-path-cache.ts                       # Mới: peekLearningPath, fetchLearningPathCached, clearLearningPathCache
web/app/components/advisor/role-compare.tsx          # entry_cell_id, câu N/M, danh sách mang sang, link #120, tải trước vào cache
web/app/components/advisor/learning-path-screen.tsx  # Đọc bản tải trước khi đổi vai trò
web/tests/setup.ts                                   # Xóa cache sau mỗi test
web/tests/advisor-compare-share.test.tsx             # Thêm test; sửa câu chữ của 2 test cũ
```

`web/lib/learning-path.ts` (#212, #217) không đổi: cache nằm ở file riêng.
