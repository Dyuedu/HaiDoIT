# TDD: Lưu kỹ năng đã tick trong trình duyệt

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Test chạy trong jsdom, `localStorage` thật của jsdom, xóa trước mỗi test.

Lệnh:

```text
cd web && npx vitest run tests/fr14-luu-tick-trinh-duyet.test.tsx
```

## Các hành vi

1. Tick Java, gỡ màn, dựng lại → Java vẫn tick.
2. Sau khi tick, `localStorage` chỉ có `haido:profile`, đúng hình `{v, role, level, skills}`.
3. Bỏ tick → mã ra khỏi `skills`.
4. Đổi vai trò, cấp → `role`, `level` đã lưu đổi; `skills` giữ nguyên.
5. Mở không `role`, hồ sơ có `backend` → màn dùng Backend.
6. `localStorage` ném lỗi → màn không vỡ, ô vẫn tick.

## RED web (2026-11-16)

Lệnh chạy cả sáu file test mới của màn (từ ổ `D:\` viết hoa: chạy từ `/d/...` của Git Bash làm Vitest nạp hai bản `vitest` và mọi file, kể cả test cũ, báo "failed to find the current suite"; đó không phải RED):

```text
cd web && npx vitest run tests/fr19-skill-profile.test.tsx tests/fr18-role-for-title.test.tsx tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx tests/fr14-luu-tick-trinh-duyet.test.tsx tests/fr13-tim-ky-nang-song-ngu.test.tsx tests/fr18-fr19-us-a2-ac.test.tsx
```

- `fr19-skill-profile`, `fr18-role-for-title`, `fr22-mo-lo-trinh-tu-ky-nang`, `fr13-tim-ky-nang-song-ngu`: không nạp được, `Failed to resolve import` `@/lib/skill-rates`, `@/lib/role-for-title`, `@/lib/skill-profile-view`, `@/lib/vocab` (chưa có).
- `fr14-luu-tick-trinh-duyet`: 6/6 failed, `Unable to find role="list" and name /Kỹ năng theo tỷ lệ tin yêu cầu/` (trang vẫn là trang giữ chỗ của #147).
- `fr18-fr19-us-a2-ac`: 7/8 failed cùng lý do; test khóa tên xanh sẵn.

## GREEN web (2026-11-16)

- Lượt đầu sau khi viết màn: 58 passed, 2 failed (`fr13`): ô tìm kỹ năng bị `disabled` tới khi danh sách kỹ năng về, chữ gõ sớm bị mất. Đây là lỗi thật của màn: bỏ `disabled`, kết quả hiện khi danh sách về. Không sửa test.
- `npm run lint` chặn `setState` đồng bộ trong effect khi đọc hồ sơ. Đổi sang `useSyncExternalStore` với `web/lib/profile-store.ts` (server và lần hydrate đầu dùng hồ sơ rỗng).
- Cổng AD-23 chặn `localStorage.getItem/setItem` trong file test; test gieo và đọc hồ sơ bằng `writeProfile`/`readProfile` của `haido-keys.ts`.
- `npx vitest run` → 21 files, 281 passed; `npx tsc --noEmit`, `npm run lint` sạch; `npm run build` xong (`/ho-so-ky-nang`, `/co-van` động).
- `uv run pytest -q` → 1018 passed, 217 skipped; `tools/gates/check_gates.py` → 8 pass, 2 skip, 0 fail.
- Chrome headless trên `next start` với API local (nguồn giả), `/ho-so-ky-nang?role=backend&level=entry`:
  - 360×640: không cuộn ngang (360/360), 15 dòng, không ô bấm nào thấp hơn 44px.
  - 1280×900: không cuộn ngang, không ô bấm nào thấp hơn 44px.
  - Tick Java rồi tải lại: Java vẫn tick, dòng đếm "1/6 kỹ năng cốt lõi bạn đã có" (số của API).
  - Chạm Spring Boot: `/co-van?role=backend&level=entry&skill=spring_boot`, tiêu đề "Lộ trình học: Backend".
  - Chức danh "Lập trình viên Java" qua phép 6 thật: "Hải Đồ dùng vai trò Backend cho chức danh này.", URL `?role=backend&level=entry`.

## Đợt 2 (2026-11-17, #151): ô đủ mẫu mà mọi kỹ năng hiếm

Lý do: API thật trả `rows = []`, `core_size = 0`, `have_core = 0` khi ô đủ mẫu mà mọi kỹ năng dưới θ_common; `isSkillRatesEnvelope` từng coi `rows` rỗng là hỏng. Sửa `web/lib/skill-rates.ts` (rỗng hợp lệ chỉ khi `core_size === 0`), `web/lib/skill-profile-view.ts` (`emptyText`, không dòng đếm "0/0"), `web/app/components/skill-profile/skill-profile-screen.tsx` (câu thay danh sách). Các AC đang có của issue này không đổi; thêm một trường hợp biên.

- RED: `npx vitest run tests/fr19-skill-profile.test.tsx` → 2 failed, 23 passed (rỗng với `core_size = 0` bị từ chối; màn hiện lỗi thay câu giải thích). Chi tiết ở `specs/151-ty-le-ky-nang-that/tdd.md` đợt 2.
- GREEN (chạy thật): `npx vitest run` → 22 files, 302 passed; `npx tsc --noEmit`, `npm run lint` sạch.

## Đợt #324 (2026-11-19): câu chữ trên màn viết lại

Lý do: #324 viết lại chữ hiển thị bằng tiếng Việt dễ hiểu (bỏ nhãn `n = `, "snapshot", "entry-level"; câu thiếu mẫu "Mới có X tin, cần ít nhất 30"; khung nguồn "Đang xem", "Cập nhật", tên nguồn). File của issue này bị đụng: `web/lib/skill-profile-view.ts`, `web/lib/newcomer-roles-view.ts`. Số, thứ tự và ẩn số theo ngưỡng không đổi. Hành vi và AC của issue này không đổi.

- RED và GREEN: `specs/324-cau-chu-de-hieu/tdd.md` (RED 42 failed / 299 passed; GREEN 357 passed, chạy `npx vitest run` từ PowerShell).

## Đợt #330 (2026-11-19): danh sách thành biểu đồ, AC của issue này không đổi

Lý do: #330 thêm thanh vào danh sách người mới, lollipop vào danh sách kỹ năng theo vai trò, bảng số cho cả hai và biểu đồ cơ cấu cấp bậc (`web/lib/newcomer-roles-view.ts`, `skill-roles-view.ts`, `market-overview-view.ts`, các component trong `web/app/components/insights/`). Chữ, số, thứ tự và luật ẩn số không đổi. Bộ quét DEC-6 trong `web/tests/fr37-newcomer-list.test.tsx` miễn thêm `table` (bảng số là ô số theo thiết kế).

- RED và GREEN: `specs/330-bieu-do-nguoi-moi-ky-nang/tdd.md` (`npx vitest run` → 373 passed).

## Đợt #217 (2026-11-25): lộ trình học thành chủ đề

Lý do: sửa file mà issue này từng đụng (trong số `fake_market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tools/gates/check_gates.py`, `web/lib/learning-path.ts`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/217-man-lo-trinh/tdd.md` đợt 4.

## Đợt #216 (2026-11-25): lộ trình thật trong StatMarket

Lý do: sửa file mà issue này từng đụng (trong số `stat_market.py`, `check_gates.py`, `envelope-meta.md`, `compose.prod.yml`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/216-lo-trinh-that/tdd.md`.

## Đợt #200 (2026-12-02)

Lý do: sửa `web/lib/profile-store.ts`: thêm `getGapSnapshot`/`saveGapDecisions` cùng cơ chế nghe với hồ sơ; `clearAllProfileData` đặt lại cả câu trả lời. Hành vi lưu tick của #206 không đổi.

RED và GREEN: `specs/119-cv-thieu-ky-nang/tdd.md`.

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07

Khi localStorage chặn ghi, giữ bộ nhớ qua đổi màn trong cùng tài liệu và báo tình trạng ở Hồ sơ và Cố vấn. Không thay khóa lưu. Xem test FR-14 AD-23 ở specs/210-luu-ky-nang-trong-phien.

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm nội dung của #115). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) đổi:

- `web/tests/helpers/skill-profile.ts`: thêm fixture và route `language-shares` cho helper dùng chung của màn hồ sơ kỹ năng; không có test nào chạy đỏ riêng cho thay đổi này (dữ liệu hoặc helper dùng chung).

RED: là các số đỏ ở trên, đo ngày 2026-12-07 bằng cách chạy bản test cũ (lấy từ HEAD) trên code mới; không test nào đỏ vì hành vi của issue này đổi. GREEN: bản test hiện hành xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`check_gates`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.


## Đợt 2026-12-08 (#117, web)

Lý do sửa: #117 sửa file web mà issue này từng đụng: `web/lib/skill-profile-view.ts` (thêm trường `pairsHref` vào `SkillProfileLine` (dựng bằng `skillPairsHref(role, skill)`); `pathHref`, `learningPathHref` không đổi); `web/app/components/skill-profile/skill-list.tsx` (thêm liên kết "Hay đi cùng" (tên truy cập `Hay đi cùng <kỹ năng>`, cao tối thiểu 44px) ở mỗi dòng; ô tick và liên kết "Xem lộ trình học" không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi); `web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` (thu hẹp bốn truy vấn liên kết (dòng 49, 53, 64, 66) về liên kết lộ trình: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }`, `queryByRole("link")` (dòng đã tick, Java và Spring Boot sau khi tick) thành `queryByRole("link", { name: /lộ trình/ })`, `getByRole("link")` (sau khi bỏ tick) thành `getByRole("link", { name: /lộ trình/ })`. Lý do: mỗi dòng giờ có thêm liên kết "Hay đi cùng" nên truy vấn "mọi liên kết" khớp nhiều hơn một. Điều các test chứng minh không yếu đi: dòng chưa tick có liên kết lộ trình tới `/co-van?role=backend&level=entry&skill=spring_boot`, dòng đã tick không có liên kết lộ trình, tick thì mất, bỏ tick thì trở lại); `web/tests/fr18-fr19-us-a2-ac.test.tsx` (dòng 118 của AC7 FR-22: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }` (liên kết "Hay đi cùng Spring Boot" cũng chứa tên kỹ năng); vẫn kiểm `href` là `/co-van?role=backend&level=entry&skill=spring_boot`). Hành vi và AC của issue này không đổi. RED: bản test cũ (lấy từ `origin/main`) của hai file `fr22-mo-lo-trinh-tu-ky-nang.test.tsx` và `fr18-fr19-us-a2-ac.test.tsx` chạy trên code web mới: 3 test đỏ ("Found multiple elements with the role link" ở cả hai file; "expected <a> to be null" ở dòng đã tick của fr22), đo ngày 2026-12-08. GREEN: bản đã thu hẹp xanh; `cd web && npx vitest run` toàn bộ xanh (số liệu cuối ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `web/tests/fr19-skill-profile.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.
