# TDD: Gọn gốc repo

Theo `docs/templates/test-driven-tdd/test-driven-development.md` (đường dẫn này không đổi).

Lệnh:

```text
uv run pytest -q tests/tools/test_gh369_goc_repo.py
```

## Các hành vi

1. Thư mục cấp một được track (bỏ thư mục chấm) đúng mười thư mục.
2. Ngoài `specs/`, `scraper/data/`, `web/package-lock.json`: `_bmad-output` chỉ xuất hiện trong link tới tag `archive/bmad`; không còn `haido_pipeline`; `loadtest/` luôn có `tools/` đứng trước.
3. Có `docs/DOD.md`, `docs/design/DESIGN.md`, `docs/design/EXPERIENCE.md`; PR template trỏ tới `docs/DOD.md`.

## RED (2026-12-04)

- `uv run pytest -q tests/tools/test_gh369_goc_repo.py` → 4 failed. Gốc còn thêm `_bmad-output`, `haido_pipeline`, `loadtest`, `prototype`, `reports`, `research`; 11 file trỏ tới `_bmad-output` hay đường dẫn cũ (đầu tiên là `.cursor/rules/sdd-tdd.mdc`); chưa có `docs/DOD.md`.

## GREEN (2026-12-04)

- Tag `archive/bmad` (có chú thích) tại `3272fed`, commit cuối còn `_bmad-output/`.
- `uv run pytest -q tests/tools/test_gh369_goc_repo.py` → 4 passed.
- `uv run pytest -q` → 1 error lúc nạp: `test_gh342_loadtest_seed.py` ghép `ROOT / "loadtest" / "k6"`. Test của #369 không bắt được kiểu ghép đường dẫn này. Thêm luật cho `"loadtest" /` → test chạy lại 1 failed, 3 passed (đúng file đó); sửa file → `uv run pytest -q` → 1937 passed, 369 skipped.
- `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail. `uv run ruff check .` sạch. Test scraper → 106 passed, 9 skipped.
- Đã xóa local `chrome_topcv_profile/`, `research_notes/`. Gốc còn đúng mười thư mục.
- `docs/DOD.md` mục 14 đổi nơi ghi trạng thái từ `sprint-status.yaml` của BMAD (đã xóa) sang dòng `Status` của spec, theo CLAUDE.md.

## Đợt (2026-12-04): rebase lên main sau #164, #180–#183

Lý do: `main` thêm `tests/tools/test_gh164_ad7_work_model.py` còn quét `haido_pipeline`.

- RED: `uv run pytest -q -x` → 1 failed, 2134 passed: `test_gh369_khong_con_haido_pipeline_va_loadtest_o_goc`.
- GREEN: bỏ `haido_pipeline` khỏi test #164; `uv run pytest -q` → 2136 passed, 412 skipped; `check_gates.py` → 10 pass; `ruff check .` sạch.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`check_gates`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-10 (#391)

Lý do: #391 sửa file chung với issue này (`deploy.yml`, `vps-deploy.sh`, `daily.sh`, `compose.scraper.yml` hoặc `.env.example`) để thêm Airflow và gỡ lake MinIO. Hành vi và AC của issue này không đổi, nên không có RED mới. GREEN: `uv run pytest -q` → 2923 passed, 559 skipped. RED/GREEN: `specs/391-airflow-gcp/tdd.md`, đợt 2026-12-10.

## Đợt 2026-12-10 (#400)

Lý do: #400 sửa file chung với issue này (`deploy/daily.sh` thêm chế độ `step` cho DAG `haido_crawl` và đo RAM, `scraper/pipeline.py` thêm `crawl --strict`, `deploy/vps-deploy.sh` ghi `DOCKER_GID` và không tạo lại Airflow giữa lượt đêm, `deploy.yml` chép hai file crontab). Lượt `daily.sh` đầy đủ giữ nguyên thứ tự và lệnh. Hành vi và AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/400-crawl-tren-airflow/tdd.md`. GREEN: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped.
