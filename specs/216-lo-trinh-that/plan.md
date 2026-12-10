# Implementation Plan: API trả lộ trình đã xếp kèm tỷ lệ của từng kỹ năng

**Branch**: `gh-216-lo-trinh-that` | **Date**: 2026-11-25 | **Spec**: [spec.md](spec.md)

## Summary

Chuyển phần ghép của app demo (#217) vào `StatMarket`, thêm dấu rà soát cho nội dung. App demo chỉ còn bỏ qua dấu đó.

## Project Structure

```text
haido_api/stat_path.py                          # mới: Review, RolePath, load_paths, not_ready, ready
haido_api/content/learning_path.json            # chuyển từ fixtures/draft_learning_path.json, thêm review
haido_api/stat_market.py                        # learning_path, _path_for, _path_not_ready
haido_api/draft_path.py                         # chỉ còn ghi đè _path_for
tools/gates/check_gates.py                      # FR-24 quét đường dẫn mới
deploy/compose.prod.yml                         # chú thích
docs/api/envelope-meta.md
tests/api/test_fr22_learning_path_stat.py       # mới
tests/api/test_fr22_learning_path_draft.py
tests/api/test_fr22_learning_path.py            # bỏ test 404 của nguồn stat
tests/tools/test_fr24_loi_dan_khong_so.py
```

## Complexity Tracking

Issue chưa có `specs/` mà file bị đụng: #2, #93, #140, #162, #259, #263 (ghi trong mô tả PR).

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`, `tests/api/test_ad17_meta_nguon_stat.py`, `tests/api/test_fr22_learning_path_draft.py`, `tests/api/test_fr22_learning_path_stat.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

## Sửa sau (2026-12-04, #369)

`tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Xem `specs/369-gon-goc-repo/`.

## Đợt #371 (2026-12-05)

`haido_api/stat_path.py` (bỏ `Review`, `DRAFT_NOTE`; thêm kiểm tra lúc nạp), `haido_api/stat_market.py`, `haido_api/demo.py`, `haido_api/content/learning_path.json`, `tools/gates/check_gates.py` đổi; `haido_api/draft_path.py` đã xóa. Test: `tests/api/test_fr22_learning_path_stat.py`, `tests/api/test_fr22_learning_path_draft.py`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/language-shares` vào danh sách route và một hàng ngoại ngữ vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

File code: `haido_api/stat_path.py` (kiểm `resources`, `resource_domains`, `not_on_path` ở `ready`/`not_ready`), `haido_api/learning_path.py` (`missing_codes`, `build_stages` ghi `resources`), `haido_api/schemas/learning_path.py` (`ResourceKind`, `ResourceCost`, `PathResource`, `PathSkill.resources`, `LearningPathData.not_on_path`), `haido_api/fixtures/fake_learning_path.json`, `haido_api/fake_market.py`, `haido_api/advisor_service.py` và `haido_core/extract/advisor.py` (lộ trình từ CV dùng cùng hình), `tools/gates/check_gates.py` (cổng FR-24 quét `resources[].title`), `docs/api/envelope-meta.md`, `docs/api/openapi.json`; web: `web/lib/learning-path.ts`, `web/lib/learning-path-view.ts`, `web/lib/advisor-roadmap.ts`, `web/app/components/advisor/skill-panel.tsx`, `web/app/components/advisor/learning-path-screen.tsx`, `web/tests/fixtures/learning-path-*.json`.

File test: `tests/api/test_gh121_tai_lieu_lo_trinh.py` (mới), `tests/api/test_gh371_noi_dung_lo_trinh.py`, `tests/api/test_fr22_learning_path.py`, `tests/api/test_fr22_learning_path_graph.py`, `tests/api/test_fr23_blurbs.py`, `tests/api/test_gh213_order_path.py`, `tests/api/test_gh371_lo_trinh_demo.py`, `tests/tools/test_fr24_loi_dan_khong_so.py`, `web/tests/gh121-tai-lieu-lo-trinh.test.tsx` (mới), `web/tests/fr22-lo-trinh-hoc.test.tsx`.

Lộ trình từ CV (`advisor_service`): nút lấy `resources` của nội dung đã biên soạn khi có; không có thì bài tổng quan Wikipedia (tìm theo tên kỹ năng) cộng tài liệu `learn` miễn phí đã qua `_safe_resource`. `not_on_path` ở đây là kỹ năng core/common của ô mà lộ trình dựng ra không có.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
