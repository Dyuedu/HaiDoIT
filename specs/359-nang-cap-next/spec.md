# Feature Specification: Nâng Next.js khỏi dải có advisory bảo mật

**Feature Branch**: `gh-359-nang-cap-next`

**Created**: 2026-12-04

**Status**: Implemented, chờ merge. AC4 (các trang mở được trên prod) kiểm sau deploy.

**Input**: Issue #359 "Upgrade Next.js to a version without the known security advisories".

## User Scenarios & Testing

### Task ràng buộc - Web không chạy bản Next.js có advisory (Priority: P1)

Web chạy Next.js 16.4.4. `npm audit` báo 7 advisory mức moderate cho 16.0.0–16.4.4. GHSA-pc58-hwjq-p385 (chèn response giữa các client khi app tự host chuyển tiếp response) chạm đúng cách web tự host và proxy `/api/*`. `next build` 16.4.4 còn dừng lần đầu với `SecurityFatalError` (exit 1). Bản sửa là 16.5.0, không phải bản nâng major.

**Why this priority**: phải xong trước đợt thử nghiệm Sprint 7 (14/12/2026).

**Independent Test**: `npx vitest run tests/gh359-next-version.test.ts`, `npm audit`, `npm run build`.

**Acceptance Scenarios**:

1. (AC1) **Given** `web/package.json` và lockfile, **When** chạy `npm audit`, **Then** không còn advisory nào cho `next`; `next` và `eslint-config-next` cùng ghim `16.5.0`; test `gh359_ac1_*` chặn việc lùi về dưới 16.5.0 hoặc để hai gói lệch nhau.
2. (AC2) **Given** bản 16.5.0, **When** chạy `npm run build`, **Then** build xong exit 0 ngay lần đầu, không có `SecurityFatalError`.
3. (AC3) **Given** bản 16.5.0, **When** chạy vitest, `tsc`, `eslint` và hai job CI "Web - lint and build" và smoke, **Then** tất cả xanh.
4. (AC4) **Given** đã deploy, **When** mở bản đồ, Insights, hồ sơ kỹ năng, `/co-van` và Soi tin trên prod, **Then** các trang tải được.

### Edge Cases

- `npm audit` còn báo `cross-spawn`, `minimatch`, `typescript-eslint` (qua `eslint` và `eslint-config-next`). Đó là công cụ lint lúc dev; `npm audit --omit=dev` báo 0 lỗ hổng. Ngoài phạm vi #359 vì AC1 chỉ nói Next.js.
- 16.5.0 thêm gói tùy chọn `@next/safe-image-optimization-*` theo nền tảng (có bản `linux-x64-musl` cho image alpine). Smoke trên CI kiểm image thật.

## Requirements

- **FR-001**: `next` và `eslint-config-next` ghim chính xác cùng một phiên bản ≥ 16.5.0.
- **FR-002**: Không đổi code ứng dụng; hành vi các màn và proxy `/api/*` giữ nguyên (smoke CI kiểm proxy, traversal 404, API dừng 502).

## Success Criteria

- **SC-001**: `npm audit` không có mục `next`.
- **SC-002**: `next build` exit 0 lần đầu, không có lời nhắc bảo mật.

## Assumptions

- Bản vá từ 16.4.4 lên 16.5.0 giữ API của App Router; không cần sửa code.
