# Tasks: Nâng Next.js lên 16.5.0 (#359)

- [x] T001 Viết `web/tests/gh359-next-version.test.ts` (AC1): `next` ghim ≥ 16.5.0, `eslint-config-next` cùng phiên bản, bản cài thật ≥ 16.5.0.
- [x] T002 Chạy RED: test mới, `npm audit`, `npm run build` trên 16.4.4; ghi vào `tdd.md`.
- [x] T003 `npm install --save-exact next@16.5.0 eslint-config-next@16.5.0` trong `web/`.
- [x] T004 GREEN: vitest toàn bộ, `tsc --noEmit`, `eslint`, `npm run build`, `npm audit`.
- [x] T005 Smoke local: `docker compose -f deploy/compose.local.yml up -d --wait --build` và các kiểm của job smoke.
- [x] T006 Đợt ghi trong `specs/314-*/tdd.md` và `specs/316-*/tdd.md`.
- [ ] T007 Sau deploy: mở năm trang trên prod (AC4).
