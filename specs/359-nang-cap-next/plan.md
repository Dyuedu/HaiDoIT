# Implementation Plan: Nâng Next.js lên 16.5.0 (#359)

**Branch**: `gh-359-nang-cap-next` | **Date**: 2026-12-04 | **Spec**: `spec.md`

## Summary

Đổi `next` và `eslint-config-next` từ 16.4.4 lên 16.5.0 (ghim chính xác), cập nhật lockfile bằng `npm install --save-exact`. Thêm một test vitest chặn việc lùi phiên bản. Không đổi code ứng dụng.

## Technical Context

- Node 24 trên CI (`.github/workflows/ci.yml`), engines `^22.22.2 || >=24.15.0`.
- Prod không chạy `next build` (AD-15): image được build trên CI rồi deploy.

## Files

```text
web/package.json                       # next, eslint-config-next: 16.4.4 → 16.5.0
web/package-lock.json                  # lockfile theo npm install
web/tests/gh359-next-version.test.ts   # mới: test gh359_ac1_*
specs/314-ban-do-3d/tdd.md             # đợt ghi #359 (file chung web/package.json)
specs/316-ban-do-3d-theo-prototype/tdd.md
```

## Ngoài phạm vi

- Advisory của công cụ lint dev (`cross-spawn`, `minimatch`, `typescript-eslint`): không vào image prod.
