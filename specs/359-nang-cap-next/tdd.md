# TDD: nâng Next.js lên 16.5.0 (#359)

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Việc này chỉ đổi phiên bản phụ thuộc. Test mới giữ AC1 không bị lùi; các AC còn lại kiểm bằng lệnh thật.

Lệnh (trong `web/`):

```text
npx vitest run tests/gh359-next-version.test.ts
npm audit
npm run build
npx vitest run ; npx tsc --noEmit ; npm run lint
(gốc repo) HAIDO_LOCAL_DB_PORT=5434 docker compose -p haido359 -f deploy/compose.local.yml up -d --wait --build
          rồi chạy đúng khối lệnh của bước "Verify web runtime and proxy" trong .github/workflows/ci.yml
```

## Các hành vi

`web/tests/gh359-next-version.test.ts`:

1. `gh359_ac1` `package.json` ghim `next` chính xác và ≥ 16.5.0.
2. `gh359_ac1` `eslint-config-next` cùng phiên bản với `next`.
3. `gh359_ac1` bản `next` thật sự cài (`node_modules/next/package.json`, theo lockfile) ≥ 16.5.0.

## RED

Chạy 2026-12-04 trên `origin/main` (931067f), sau `npm ci`, trước khi đổi phiên bản:

- `npx vitest run tests/gh359-next-version.test.ts` → 2 failed, 1 passed. Hai test phiên bản đỏ vì `next` là 16.4.4; test "cùng phiên bản" xanh sẵn (cả hai đều 16.4.4).
- `npm audit` → `next` moderate, dải `16.0.0 - 16.4.4`, đủ 7 advisory của issue. Tổng 9 (8 moderate, 1 critical); 8 cái còn lại thuộc `cross-spawn`, `minimatch`, `typescript-eslint`.
- `npm run build` → exit 1, `Error [SecurityFatalError]: Your version of Next.js is affected by a known security vulnerability.`

## GREEN

Sau `npm install --save-exact next@16.5.0 eslint-config-next@16.5.0` (chỉ đổi `package.json` và `package-lock.json`):

- `npx vitest run` → 45 file, 570 passed (gồm 3 test `gh359_ac1`).
- `npx tsc --noEmit` exit 0; `npm run lint` sạch.
- `npm run build` → exit 0 ngay lần đầu, `Next.js 16.5.0 (Turbopack)`, không có `SecurityFatalError`; đủ route `/`, `/insights`, `/ho-so-ky-nang`, `/co-van`, `/soi-tin`, `/api/[...path]`.
- `npm audit` → không còn mục `next`; còn 8 (7 moderate, 1 critical) ở `cross-spawn`, `minimatch`, `typescript-eslint`, đều qua `eslint`/`eslint-config-next`. `npm audit --omit=dev` → 0 lỗ hổng.
- Smoke local bằng image thật (project `haido359`): khối lệnh smoke của CI exit 0 (trang chủ và Soi tin đúng `aria-current`, proxy `/api/v1/city-shares` có `data` và `meta`, traversal 404, API dừng trả 502 `api_unavailable`). `/`, `/insights`, `/ho-so-ky-nang`, `/co-van`, `/soi-tin` trả 200.

AC4 (các trang trên prod) kiểm sau deploy.
