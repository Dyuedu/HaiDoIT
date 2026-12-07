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
