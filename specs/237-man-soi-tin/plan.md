# Plan: Màn "Soi tin" (#233, #236, #237)

Theo `docs/templates/spec-driven-sdd/plan-template.md`, bỏ phần riêng của Spec Kit.

## Tóm tắt

Một màn client (`SoiTinScreen`) chạy hai bước của #230. Hàm thuần `posting-view.ts` biến kết quả bước một và envelope bước hai thành bản nhìn tiếng Việt; các component chỉ vẽ.

## Công nghệ

Next.js (App Router), React 19 `useSyncExternalStore`, Tailwind token của các màn có sẵn, Vitest + Testing Library. Không thêm phụ thuộc.

## File code

- `web/lib/posting-view.ts` (mới): `MAX_TEXT_CHARS`, `textCounter`, `buildReadRefusal`, `buildCheckView`, `errorView`.
- `web/app/components/soi-tin/soi-tin-screen.tsx` (mới): state, gọi `fetchPostingRead`/`fetchPostingCheck`, hủy lời gọi cũ.
- `web/app/components/soi-tin/paste-form.tsx` (mới): ô dán, bộ đếm, dòng không được lưu, nút.
- `web/app/components/soi-tin/role-level-bar.tsx` (mới): hai ô chọn (dùng `FilterSelect`), nhãn quay về ô.
- `web/app/components/soi-tin/match-result.tsx` (mới): mức khớp, nhóm, kỹ năng, đầu CV, khung không hồ sơ, hai mục đang hoàn thiện, chân trang.
- `web/app/soi-tin/page.tsx` (sửa): bỏ nhãn "Đang phát triển", hiện `SoiTinScreen`; tiêu đề giữ "Soi tin".

## File test

- `web/tests/gh237-soi-tin-view.test.ts` (mới): hàm thuần trên fixture `posting-*.json`.
- `web/tests/gh233-gh236-gh237-soi-tin-screen.test.tsx` (mới): màn thật với `fetch` giả.

## Dùng lại, không đổi

`web/lib/posting.ts`, `web/lib/profile-store.ts`, `web/lib/labels.ts` (`ROLE_OPTIONS`, `LEVEL_OPTIONS`), `web/lib/city-shares-view.ts` (`formatPercent`, `formatCount`, `formatDate`), `web/lib/source-labels.ts`, `web/app/components/map/filter-select.tsx`, `web/app/components/map/load-error.tsx`.

## Rủi ro

- Mục `market` hoặc `warnings` sang `ready` (#240–#247) thì màn vẫn hiện "đang hoàn thiện" cho tới khi có lát vẽ chúng; ghi rõ ở báo cáo, không hiện số.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
