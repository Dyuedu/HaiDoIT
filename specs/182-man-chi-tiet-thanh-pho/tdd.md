# TDD: màn chi tiết thành phố (#182, #183)

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Chỉ có web; không có Python nên không chạy `pytest`.

Lệnh (trong `web/`):

```text
npx vitest run tests/fr34-city-detail-view.test.ts tests/fr34-city-detail-screen.test.tsx
npx vitest run ; npx tsc --noEmit ; npx eslint . ; npm run build
(ở gốc) uv run python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24
```

## Các hành vi

`web/tests/fr34-city-detail-view.test.ts` (11 test, hàm thuần): thứ tự vai trò giữ nguyên, tỷ trọng và n, tỷ lệ entry-level (có số và `null_data`), kiểu làm việc đủ mẫu (bốn dòng), "không ghi" không cộng vào onsite, dưới ngưỡng "(18/30 ...)", chưa đo, mờ theo `display` và đúng nhãn của bản đồ, đường dẫn hồ sơ có cấp bậc, chú thích.

`web/tests/fr34-city-detail-screen.test.tsx` (16 test, `MapScreen` thật):

1. Mở từ lối 2D: vai trò, entry, remote và hybrid, một chú thích duy nhất.
2. Bộ lọc gửi đi giống `city-shares`; tải lại khi đổi vai trò và cấp bậc.
3. Mở từ lối Bảng; từ lối 3D (chọn cột rồi bấm nút).
4. Thay panel tóm tắt, đóng thì tóm tắt trở lại và focus về nút mở.
5. Focus vào tiêu đề khi mở; Esc đóng.
6. Bấm nơi khác: bỏ response muộn của nơi cũ.
7. Kiểu làm việc: đủ mẫu, dưới ngưỡng và `mostly_unstated`, chưa đo.
8. Mờ vai trò dưới 30 tin; đường dẫn hồ sơ kỹ năng (kể cả đổi cấp bậc).
9. Đang tải; 404 `unknown_cell`; lỗi thử lại được và "Thử lại"; không đọc được.

Fixture: `city-shares-*.entry.json` và `city-detail-*.entry.json`, cùng snapshot 2026-11-03.

## RED

Chạy 2026-12-04, sau khi viết hai file test và helper, trước khi viết code:

- `npx vitest run tests/fr34-city-detail-view.test.ts tests/fr34-city-detail-screen.test.tsx` → 2 file failed, 16 test failed. File view không import được `@/lib/city-detail-view` (chưa có), nên 11 test của file này chưa chạy. 16 test của file screen đều đỏ: `Unable to find an accessible element with the role "button" and name "Xem chi tiết Hà Nội"` (chưa có nút).

## GREEN

Sau khi viết `city-detail-view.ts`, `detail-button.tsx`, `city-detail-panel.tsx` và nối vào `map-screen.tsx`, `map-3d.tsx`, `share-bars.tsx`, `share-table.tsx`:

- Lần đầu: 27 test, 3 failed, 24 passed. Cả ba là lỗi của test: chú thích nằm ngoài vùng "Chi tiết ..." nên `panel.textContent` không có ngày (sửa thành đếm ngày trên cả màn); nhãn ô cấp bậc là "Mọi cấp bậc", không phải "Tất cả". Sửa test, không sửa code. → 27 passed.
- `npx vitest run` (cả bộ) lần 1: 3 failed của test cũ (`fr33-level-filter`, `fr33-map-screen`: bảng thêm cột, thứ tự Tab thêm nút) và `eslint` báo `react-hooks/immutability` vì panel gán vào ref nhận từ props. Sửa: nút của bảng nằm trong `<th scope="row">` nên bảng giữ bốn cột; `focusOnOpen` đổi từ ref sang state; test "Tab đi qua ..." của `fr33-map-screen.test.tsx` bỏ các nút "Xem chi tiết" mới xen vào (thứ tự cũ vẫn được kiểm; vòng lặp 12 lên 18 lần Tab).
- Kết quả cuối: `npx vitest run` → 46 file, 594 passed. `npx tsc --noEmit` sạch. `npx eslint .` sạch. `npm run build` xong. 10 cổng PASS, gồm FR-25/31/47.

## Mutation

Ba mutant trong `web/lib/city-detail-view.ts`, mỗi lần chạy hai file test mới, rồi khôi phục (so `cmp` với bản sao):

1. Nhãn mẫu nhỏ dùng `n` của ô tổng thay vì ô vai trò → 3 failed, 24 passed (killed).
2. Dòng onsite cộng cả `unstated` → 5 failed, 22 passed (killed).
3. Đường dẫn hồ sơ bỏ cấp bậc (`roleProfileHref(row.role)`) → 2 failed, 25 passed (killed).

## Đợt review (2026-12-04)

Lý do: sửa review nhỏ trên thay đổi chưa commit: panel biến mất khi bản đồ tải lại, Esc chỉ chạy khi focus trong panel, thanh mẫu nhỏ dùng `opacity-40` riêng, nút bảng tràn ở 360px. Test AC3 mang nhãn FR-33 vì quy tắc mờ theo bản đồ (FR-33/NFR-8). Quyết định cho nơi không có cột ở bộ lọc mới: panel ở lại và ghi thông báo 404.

RED: `npx vitest run tests/fr34-city-detail-screen.test.tsx` → 6 failed, 17 passed (23 test). 6 test mới đỏ vì: panel biến mất khi bản đồ tải lại; panel không đóng khi bản đồ lỗi; Esc ngoài panel không đóng (2 test); lớp thanh khác lớp bản đồ (còn `opacity-40`); nút bảng chưa có biểu tượng và chữ `sr-only`. Test "404 ở bộ lọc mới" đã xanh sẵn, giữ làm test chốt hành vi.

GREEN: sửa `map-screen.tsx`, `city-detail-panel.tsx`, `detail-button.tsx`, `share-table.tsx` → cùng file: 23 passed.

Mutant (mỗi lần chạy file trên, rồi khôi phục, `cmp` khớp bản sao):
1. Bỏ điều kiện giữ panel khi bản đồ đang tải (`|| selectedCity !== null`) → 2 failed, 21 passed (killed). Bỏ `setSelectedCity(null)` khi bản đồ lỗi → 1 failed (killed).
2. Bỏ điều kiện bỏ qua ô nhập/ô chọn của Esc → 1 failed, 22 passed (killed).
3. Thanh trong panel quay lại `opacity-40` thay `styles.fill` → 1 failed, 22 passed (killed).

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`check_gates`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.
