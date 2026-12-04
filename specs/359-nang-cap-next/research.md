# Research (#359)

Việc này là nâng phiên bản phụ thuộc, không phải chức năng mới, nên không so ý tưởng với repo khác. Nguồn đã đọc:

- Kết quả `npm audit --json` trong `web/` (2026-12-04): `next` dải `16.0.0 - 16.4.4`, 7 advisory, mọi dải đều kết thúc ở `<=16.4.4`.
  - GHSA-mfr8-8qww-v76h, GHSA-vc7v-qv4w-wrv8, GHSA-7qx7-33qx-rqx2, GHSA-f3mh-rxg3-f5g2, GHSA-pc58-hwjq-p385, GHSA-rhh4-g77r-r9qj, GHSA-vvgp-ww4w-46vf (link trong issue #359).
- `npm view next@16 version`: có 16.4.5, 16.4.6 và 16.5.0.

## Lấy gì, không lấy gì

- **Lấy 16.5.0**: issue chọn bản này. Nó là bản minor mới nhất của 16, không phải bản nâng major, và `npm audit` sau khi cài không còn mục `next`.
- **Không lấy 16.4.5/16.4.6**: dải advisory kết thúc ở 16.4.4 nên các bản này có thể cũng đã vá, nhưng issue và AC chốt 16.5.0; không có lý do giữ lại 16.4.x.
- **Không chạy `next upgrade --agent=security`** mà `next build` 16.4.4 gợi ý: lệnh này tự sửa repo theo cách riêng. Đổi phiên bản bằng `npm install --save-exact` cho diff rõ, chỉ gồm `package.json` và lockfile.
- **Không xử lý** advisory của `cross-spawn`, `minimatch`, `typescript-eslint`: chỉ ở công cụ lint dev, `npm audit --omit=dev` báo 0.
