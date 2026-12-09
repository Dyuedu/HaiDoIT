# Implementation Plan: Bỏ bước giảng viên rà soát nội dung lộ trình

**Branch**: `gh-371-bo-ra-soat-lo-trinh` | **Date**: 2026-12-05 | **Spec**: [spec.md](spec.md)

## Summary

Bỏ `review` khỏi nội dung và code; thay bằng kiểm tự động lúc nạp. App demo dùng `StatMarket` như prod.

## Project Structure

```text
haido_api/stat_path.py                          # bỏ Review, DRAFT_NOTE; thêm kiểm tra lúc nạp
haido_api/stat_market.py                        # _path_for, bỏ lưu ý nháp
haido_api/draft_path.py                         # xóa
haido_api/demo.py                               # dùng load_sources()
haido_api/content/learning_path.json            # bỏ review, viết lại _note
haido_api/market_source.py, haido_api/routes/market.py, haido_api/schemas/learning_path.py, haido_api/learning_path.py   # docstring
haido_core/vocab/skills.py                      # docstring
tools/gates/check_gates.py                      # _FR24_KEYS["role"]
deploy/compose.demo.yml, deploy/compose.prod.yml # chú thích
docs/api/envelope-meta.md, docs/api/openapi.json, docs/data/vocabulary.md
tests/api/test_gh371_noi_dung_lo_trinh.py       # mới
tests/api/test_fr22_learning_path.py            # vai trò sẵn sàng đọc từ load_paths()
tests/api/test_fr22_learning_path_stat.py       # bỏ test review
tests/api/test_gh371_lo_trinh_demo.py           # đổi tên từ test_fr22_learning_path_draft.py; StatMarket thay DraftPathMarket
tests/api/test_ad17_meta_nguon_stat.py          # vai trò mẫu not_ready chọn lúc chạy; meta của lộ trình ready
tests/tools/test_fr24_loi_dan_khong_so.py       # cổng từ chối khóa review ở cấp vai trò
haido_core/vocab/skills_seed.json               # bỏ ghi chú "#96 sẽ thay file này"
tests/api/test_gh213_order_path.py              # REVIEWED -> CONTENT
```

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/language-shares` vào danh sách route và một hàng ngoại ngữ vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

File code: `haido_api/stat_path.py` (kiểm `resources`, `resource_domains`, `not_on_path` ở `ready`/`not_ready`), `haido_api/learning_path.py` (`missing_codes`, `build_stages` ghi `resources`), `haido_api/schemas/learning_path.py` (`ResourceKind`, `ResourceCost`, `PathResource`, `PathSkill.resources`, `LearningPathData.not_on_path`), `haido_api/fixtures/fake_learning_path.json`, `haido_api/fake_market.py`, `haido_api/advisor_service.py` và `haido_core/extract/advisor.py` (lộ trình từ CV dùng cùng hình), `tools/gates/check_gates.py` (cổng FR-24 quét `resources[].title`), `docs/api/envelope-meta.md`, `docs/api/openapi.json`; web: `web/lib/learning-path.ts`, `web/lib/learning-path-view.ts`, `web/lib/advisor-roadmap.ts`, `web/app/components/advisor/skill-panel.tsx`, `web/app/components/advisor/learning-path-screen.tsx`, `web/tests/fixtures/learning-path-*.json`.

File test: `tests/api/test_gh121_tai_lieu_lo_trinh.py` (mới), `tests/api/test_gh371_noi_dung_lo_trinh.py`, `tests/api/test_fr22_learning_path.py`, `tests/api/test_fr22_learning_path_graph.py`, `tests/api/test_fr23_blurbs.py`, `tests/api/test_gh213_order_path.py`, `tests/api/test_gh371_lo_trinh_demo.py`, `tests/tools/test_fr24_loi_dan_khong_so.py`, `web/tests/gh121-tai-lieu-lo-trinh.test.tsx` (mới), `web/tests/fr22-lo-trinh-hoc.test.tsx`.

Lộ trình từ CV (`advisor_service`): nút lấy `resources` của nội dung đã biên soạn khi có; không có thì bài tổng quan Wikipedia (tìm theo tên kỹ năng) cộng tài liệu `learn` miễn phí đã qua `_safe_resource`. `not_on_path` ở đây là kỹ năng core/common của ô mà lộ trình dựng ra không có.

## Đợt 2026-12-07 (sửa theo review của #121)

File code mới: `haido_core/domain/resource_url.py` (luật URL và danh sách tài liệu dùng chung). File sửa: `haido_api/stat_path.py` (loader dùng luật chung, từ chối `resource_domains` quá rộng, `not_on_path` trừ `have`), `haido_api/schemas/learning_path.py` (URL qua luật chung, trùng theo khóa chuẩn hóa, mô tả `not_on_path`), `haido_core/extract/advisor.py` (tài liệu từ nội dung hay dự phòng qua luật chung, mô hình bị kiểm tên miền, bỏ đọc khóa `resource` cũ, nút của vai trò thắng), `haido_api/advisor_service.py` (`not_on_path` theo nội dung trừ kỹ năng đã có), `haido_api/fake_market.py` (`not_on_path` trừ `have`), `haido_api/content/learning_path.json` (`resource_domains` cụ thể, chủ đề ORM), `haido_api/fixtures/fake_learning_path.json` (URL bài Wikipedia thật), `tools/gates/check_gates.py` (hoàn lại phần đổi không liên quan, chỉ giữ `resources[].title` và `resource_domains`), `web/lib/learning-path.ts`, `web/lib/advisor-roadmap.ts`, `web/app/components/advisor/skill-panel.tsx`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, các fixture `web/tests/fixtures/learning-path-*.json` (sinh lại; thêm `learning-path-backend.not-on-path.json`).

File test: `tests/api/test_gh121_tai_lieu_lo_trinh.py`, `tests/core/test_gh121_advisor_resources.py` (mới), `tests/api/test_advisor_roadmap.py`, `web/tests/gh121-tai-lieu-lo-trinh.test.tsx`.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
