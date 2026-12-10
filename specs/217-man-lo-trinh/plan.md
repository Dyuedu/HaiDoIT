# Implementation Plan: Màn lộ trình học theo chặng

**Branch**: `gh-217-man-lo-trinh` | **Date**: 2026-11-25 | **Spec**: [spec.md](spec.md)

## Summary

Thay trang giữ chỗ `/co-van` (#153) bằng màn lộ trình kiểu roadmap.sh: trục chủ đề ở giữa, cụm kỹ năng so le hai bên, đường nối SVG, ngăn chi tiết bên phải (trên điện thoại ở đáy màn). Số đọc `learning-path` (#212) với `have=`.

## Technical Context

**Language/Version**: TypeScript, Next.js 16, React 19, Tailwind 4, Vitest + Testing Library

**Primary Dependencies**: Không thêm gói (không React Flow, không dagre; xem `research.md`).

**Testing**: `cd web && npx vitest run`; `npx tsc --noEmit`, `npm run lint`, `npm run build`; Chrome headless 360, 1024, 1280px.

**Constraints**: AD-7, AD-17, AD-22, AD-23, DEC-6, FR-20, FR-23, FR-25, #134.

## Project Structure

```text
web/lib/learning-path-view.ts                          # mới: buildLearningPathView, connectorPath
web/lib/learning-path.ts                               # kiểm envelope chặt (#212)
web/lib/skill-profile-view.ts                          # learningPathHref: skill thành tùy chọn (#153)
web/app/co-van/page.tsx                                # thay trang giữ chỗ (#153)
web/app/components/advisor/learning-path-screen.tsx    # mới
web/app/components/advisor/path-graph.tsx              # mới
web/app/components/advisor/path-node.tsx               # mới
web/app/components/advisor/skill-panel.tsx             # mới
web/app/components/advisor/path-placeholder.tsx        # xóa (#153)
web/tests/fr22-lo-trinh-hoc.test.tsx                   # mới
web/tests/helpers/learning-path.ts                     # mới
web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx         # bỏ test trang giữ chỗ, thay bằng màn thật (#153)
```

Phần demo (không sửa file API có sẵn):

```text
haido_api/draft_path.py                                # mới: DraftPathMarket
haido_api/fixtures/draft_learning_path.json            # mới: chủ đề, đồ thị, lời dẫn nháp
haido_api/demo.py                                      # mới: app demo
deploy/compose.demo.yml                                # mới: phủ lên compose.local.yml
tests/api/test_fr22_learning_path_draft.py             # mới (dùng lại _cell, _snapshot của test #151)
```

**Structure Decision**: Một DOM cho cả điện thoại và máy tính, chỉ đổi bằng CSS, để thứ tự đọc luôn là thứ tự API. Các hàng của một bên cao bằng nhau (`auto-rows-fr`) nên đường nối tính bằng tỷ lệ, không đo DOM.

## Demo bằng snapshot thật

1. Postgres của compose.local, tạo database `haido_demo`, chạy `alembic upgrade head` vào đó. Database `haido` không bị đụng.
2. Trên VPS, trong giao dịch chỉ-đọc, `COPY` `snapshots`, `stat_cells`, `stat_city_shares`, `stat_sources`, `stat_skill_rates` của các snapshot `published` hoặc `partial` cần dùng, rồi nạp bằng `psql`. Không lấy `job_*`.
3. Đặt `HAIDO_LOCAL_DB_PASSWORD` bằng mật khẩu Postgres của compose.local (file demo không chứa mật khẩu mặc định), rồi `docker compose -f deploy/compose.local.yml -f deploy/compose.demo.yml up -d --build --wait`

`DraftPathMarket` là lớp riêng, không vào `IMPLEMENTATIONS`, để không biến môi trường nào bật được nó trên prod. Phần dựng chặng dùng chung `build_stages` với `FakeMarket`.

## Đợt 4: chủ đề và chặng chọn một

Sửa hợp đồng #212 (xem `specs/212-hinh-lo-trinh-hoc/plan.md`) và cổng FR-24 (#138: quét `topics[].title` và file nháp). `DraftPathMarket` và `FakeMarket` dùng chung `build_stages`.

## Complexity Tracking

- `learning-path.ts` thuộc #212; `skill-profile-view.ts` thuộc #151, #152, #153, #324; `co-van/page.tsx` và `fr22-mo-lo-trinh-tu-ky-nang.test.tsx` thuộc #153 (và #1, không có `specs/`: ghi trong mô tả PR).
- Commit của `co-van/page.tsx` còn nhắc #154, #206, #207: hành vi của ba issue đó không đổi.

## Thay đổi sau merge (2026-11-25, #216)

Phần ghép của `DraftPathMarket` chuyển vào `haido_api/stat_path.py` và `StatMarket`; nội dung nháp chuyển sang `haido_api/content/learning_path.json`. App demo và màn không đổi.

## Thay đổi sau merge (2026-11-27, Hướng B — CV Advisor)

- Mở rộng `web/app/api/[...path]/route.ts` với `POST` proxy multipart/JSON.
- Thêm `web/lib/advisor-roadmap.ts`, `web/app/components/advisor/cv-advisor-form.tsx`; cập nhật `web/app/co-van/page.tsx`, `web/lib/learning-path-view.ts` (`DEFAULT_PATH_LEVEL`) và `web/app/components/advisor/learning-path-screen.tsx`. Chi tiết: [specs/cv-advisor-roadmap/plan.md](../cv-advisor-roadmap/plan.md).

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.demo.yml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `tests/api/test_fr22_learning_path_draft.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

## Đợt #371 (2026-12-05)

`haido_api/draft_path.py` đã xóa; `haido_api/demo.py` dùng `load_sources()`; `deploy/compose.demo.yml` bỏ chú thích bản nháp.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả). Test riêng của issue này (file do issue này thêm) không đổi. Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

File code: `haido_api/stat_path.py` (kiểm `resources`, `resource_domains`, `not_on_path` ở `ready`/`not_ready`), `haido_api/learning_path.py` (`missing_codes`, `build_stages` ghi `resources`), `haido_api/schemas/learning_path.py` (`ResourceKind`, `ResourceCost`, `PathResource`, `PathSkill.resources`, `LearningPathData.not_on_path`), `haido_api/fixtures/fake_learning_path.json`, `haido_api/fake_market.py`, `haido_api/advisor_service.py` và `haido_core/extract/advisor.py` (lộ trình từ CV dùng cùng hình), `tools/gates/check_gates.py` (cổng FR-24 quét `resources[].title`), `docs/api/envelope-meta.md`, `docs/api/openapi.json`; web: `web/lib/learning-path.ts`, `web/lib/learning-path-view.ts`, `web/lib/advisor-roadmap.ts`, `web/app/components/advisor/skill-panel.tsx`, `web/app/components/advisor/learning-path-screen.tsx`, `web/tests/fixtures/learning-path-*.json`.

File test: `tests/api/test_gh121_tai_lieu_lo_trinh.py` (mới), `tests/api/test_gh371_noi_dung_lo_trinh.py`, `tests/api/test_fr22_learning_path.py`, `tests/api/test_fr22_learning_path_graph.py`, `tests/api/test_fr23_blurbs.py`, `tests/api/test_gh213_order_path.py`, `tests/api/test_gh371_lo_trinh_demo.py`, `tests/tools/test_fr24_loi_dan_khong_so.py`, `web/tests/gh121-tai-lieu-lo-trinh.test.tsx` (mới), `web/tests/fr22-lo-trinh-hoc.test.tsx`.

Lộ trình từ CV (`advisor_service`): nút lấy `resources` của nội dung đã biên soạn khi có; không có thì bài tổng quan Wikipedia (tìm theo tên kỹ năng) cộng tài liệu `learn` miễn phí đã qua `_safe_resource`. `not_on_path` ở đây là kỹ năng core/common của ô mà lộ trình dựng ra không có.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/skill-profile-view.ts` (thêm trường `pairsHref` vào `SkillProfileLine` (dựng bằng `skillPairsHref(role, skill)`); `pathHref`, `learningPathHref` không đổi); `web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` (thu hẹp bốn truy vấn liên kết (dòng 49, 53, 64, 66) về liên kết lộ trình: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }`, `queryByRole("link")` (dòng đã tick, Java và Spring Boot sau khi tick) thành `queryByRole("link", { name: /lộ trình/ })`, `getByRole("link")` (sau khi bỏ tick) thành `getByRole("link", { name: /lộ trình/ })`. Lý do: mỗi dòng giờ có thêm liên kết "Hay đi cùng" nên truy vấn "mọi liên kết" khớp nhiều hơn một. Điều các test chứng minh không yếu đi: dòng chưa tick có liên kết lộ trình tới `/co-van?role=backend&level=entry&skill=spring_boot`, dòng đã tick không có liên kết lộ trình, tick thì mất, bỏ tick thì trở lại). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
