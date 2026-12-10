# TDD: TopCV chạy trong lượt đêm trên VPS

Theo `docs/templates/test-driven-tdd/test-driven-development.md`.

Lệnh (môi trường như job `scraper` của CI: Python 3.13, `requirements-vps.txt` + pytest; repo gốc dùng `uv`):

```text
cd scraper
python -m pytest tests -q
cd ..
uv run pytest tests/deploy -q
```

`run_topcv_main(module, monkeypatch, pages, argv)` trong `scraper/tests/test_observations.py` thay `TopCVBrowserClient` bằng client giả (trang chi tiết trả `NOT_FOUND`), đặt `sys.argv`, chạy `main()` và trả danh sách trang chi tiết đã mở. `capture_run` thay `pipeline.subprocess.run` để ghi lại lệnh và timeout.

## Các hành vi

1. `job_queue` có URL cũ, trang 1 bị chặn → file seen `job_urls = []`, `listing_complete = false`.
2. `--skip-details` → không mở trang chi tiết, listing `complete`.
3. `--limit 2` với 3 tin chờ → mở 2 trang chi tiết.
4. Không đặt biến môi trường → `DB_PATH`, `PROFILE_DIR` dưới `data/state`.
5. `pipeline.py crawl --sources topcv --skip-details --limit 5` → topcv nhận `["--skip-details", "--limit", "5"]`.
6. Linux không có `DISPLAY` → lệnh topcv bắt đầu bằng `xvfb-run`, timeout `6 * 3600`.
7. Có `DISPLAY`, hoặc momo/itviec → không bọc `xvfb-run` (3 ca).
8. `daily.sh` có `--sources momo,itviec,topcv`.
9. `Dockerfile.browser` có Chrome, xvfb, `CHROME_PATH`, `nodriver==` ghim, `playwright==1.64.1`.
10. `scraper-browser` có `shm_size: 1g`.
11. `topcv-manual.sh` không đặt `TOPCV_DB`.

## RED (2026-11-16)

`python -m pytest tests -q -p no:cacheprovider` → 6 failed, 64 passed, 9 skipped.

- Hành vi 1, 2, 3 đỏ: `sqlite3.OperationalError: unable to open database file` ở `export_jsonl`. `main()` gọi `export_jsonl()` với `db_path` mặc định bị chốt lúc định nghĩa hàm, không theo `DB_PATH`. Log của hành vi 1 có `seen: 1 jobs, listing_complete=False`: fallback đã ghi URL cũ vào file seen, rồi `process_job_queue` vỡ ở `q_title[:48]` vì tiêu đề `NULL`.
- Hành vi 4 đỏ: `PROFILE_DIR` là `<cwd>/chrome_topcv_profile`.
- Hành vi 5 đỏ: `assert [] == ['--skip-details', '--limit', '5']`, nguồn `nodriver` không nhận cờ nào.
- Hành vi 6 đỏ: lệnh bắt đầu bằng `python.exe`, không có `xvfb-run`.
- Hành vi 7 xanh sẵn: giữ để chặn bản sửa bọc nhầm momo, itviec.

`uv run pytest tests/deploy/test_gh302_topcv_tu_dong.py -q` → 4 failed (hành vi 8–11): chuỗi cần có chưa có trong file.

## GREEN (2026-11-16)

- `python -m pytest tests -q -p no:cacheprovider` → 70 passed, 9 skipped.
- `uv run pytest tests/deploy -q` → 62 passed (gồm test của #262, #273).
- Ruff không chạy trên `scraper/` trong CI; `ruff --select E,F,W` trên `topcv.py`, `pipeline.py` chỉ còn lỗi E501 (88 cột) giống các dòng cũ của hai file.

`-p no:cacheprovider`: venv thử của máy dev lỗi `No module named '_pytest.stepwise'`, không liên quan code.

## Đợt 2: lượt thử trên VPS dừng sớm (2026-11-16)

Lý do: `docker compose run --rm scraper-browser pipeline.py crawl --sources topcv --limit 5` trên VPS báo `[topcv] OK in 312s`, `seen: 705 jobs, listing_complete=True`. Các lượt chạy tay 05–10/11 thấy 2.520–2.886 tin. Log: trang 1–15 mỗi trang 50 tin, trang 16 "Không tìm thấy danh sách job". Probe ngay sau đó tải trang 16, 17: mỗi trang 50 tin, tiêu đề "Tuyển dụng 2.293 việc làm", không có trang kiểm tra Cloudflare. File seen sai đổi tên thành `seen/2026-11-16/topcv.json.test-bad`.

Hành vi mới:

12. Tiêu đề "Tuyển dụng 2.293 việc làm" → `listed_total` = 2293; không có tiêu đề → `None`.
13. Trang 2 rỗng một lần rồi có tin; trang 3 rỗng mãi → thấy 2 tin, `complete`, trang 2 gọi 2 lần, trang 3 gọi `EMPTY_PAGE_TRIES` lần.
14. Tổng 100, listing hết sau 2 tin → `listing_complete = false`, `error` có "met 2 of 100".
15. Tổng 2, thấy 2 → `listing_complete = true`.

### RED (2026-11-16)

`python -m pytest tests -q -p no:cacheprovider` → 3 failed, 71 passed, 9 skipped.

- Hành vi 12 đỏ: `AttributeError: module 'crawlers.topcv' has no attribute 'listed_total'`.
- Hành vi 13 đỏ: `assert (1 == 2)`: trang rỗng đầu tiên kết thúc listing.
- Hành vi 14 đỏ: `assert True is False` (`listing_complete`).
- Hành vi 15 xanh sẵn: giữ để chặn bản sửa đánh dấu chưa đủ khi đã đủ.

### GREEN (2026-11-16)

- `python -m pytest tests -q -p no:cacheprovider` → 74 passed, 9 skipped.

### Kiểm trên VPS (2026-11-16)

Build lại `scraper-browser` với `topcv.py` mới, chạy `pipeline.py crawl --sources topcv --skip-details`: 47 trang, `seen: 2294 jobs, listing_complete=True`, `[topcv] OK in 645s`. Tiêu đề ghi 2.293 việc làm. Trang 47 lặp lại trang 46 nên lượt dừng ở đó; lượt này không trang nào phải tải lại. 108 tin mới vào hàng đợi ở trạng thái `PENDING`.

### CI (2026-11-16)

Job "Python - ruff and pytest" đỏ ở `tests/domain/test_perm08_emails.py` (#8, chưa có `specs/`): thư TopCV phải có cụm "một lượt mỗi ngày", bản sửa đã viết "một lượt tự động mỗi ngày". Đổi câu thành "một lượt mỗi ngày, chạy tự động, ...". `uv run pytest -q` → 752 passed, 217 skipped.

## Đợt 3: ingest bỏ sót TopCV (2026-11-17)

Lý do: `daily-2026-11-17.log` có `[topcv] OK in 6978s`, `seen: 2399 jobs, listing_complete=True`, nhưng phần ingest chỉ in 7 nguồn và `done: 2579 observations` (đúng tổng 7 nguồn); kho ghi "7 lượt chạy". `scraper/ingest.py` mặc định `--sources` là `AUTO_SOURCES`, danh sách này thiếu `topcv`; `config/rules.toml` `[sources].auto` cũng thiếu, và test AD-10 bắt hai danh sách trùng nhau.

Lệnh thêm: `uv run pytest tests/core/test_ad10_rules_config.py tests/steps/test_ad4_ingest.py -q`.

Hành vi mới:

16. `ingest.AUTO_SOURCES` có `topcv`.
17. `load_rules().auto_sources` là tám nguồn, có `topcv`; `linkedin` không có.
18. Nguồn ngoài danh sách (`linkedin`) ghi `mode = "manual"` (hai test AD-4 đổi ví dụ từ `topcv`, vẫn xanh trước và sau).

### RED (2026-11-17)

- `python -m pytest tests -q -p no:cacheprovider` → 3 failed, 74 passed, 9 skipped. Hành vi 16 đỏ: `assert 'topcv' in ['zalo', 'itnavi', 'careerlink', 'vietnamworks', 'momo', 'topdev', ...]`. Hai fail còn lại thuộc #296.
- `uv run pytest tests/core/test_ad10_rules_config.py tests/steps/test_ad4_ingest.py -q` → 1 failed, 117 passed, 15 skipped. Hành vi 17 đỏ: `rules.auto_sources == AUTO` khác nhau ở `topcv`.

### GREEN (2026-11-17)

- `python -m pytest tests -q -p no:cacheprovider` → 77 passed, 9 skipped.
- `uv run pytest -q` → 1018 passed, 217 skipped. Lần chạy đầu sau khi sửa config còn 1 fail: `test_ad10_rules_mac_dinh_co_phien_ban_cua_so_va_bay_nguon` khẳng định `"topcv" not in rules.auto_sources`, tức quyết định 03/11 đã bỏ; đổi thành `linkedin` và đổi tên test sang `..._tam_nguon`.

Quan sát TopCV của snapshot `2026-11-17` không bù được: snapshot đã chốt `partial`.

### CI đợt 3 (2026-11-17)

Job "Python - ruff and pytest" (có Postgres, máy dev skip các test này) đỏ 3 test của #93 (chưa có `specs/`): `tests/steps/test_dat20_publish_step.py::test_dat20_nguon_chay_tay_loi_khong_lam_snapshot_thanh_partial` khẳng định `"topcv" not in auto_sources`; `tests/test_dat20_cli.py` cho lượt chạy của đúng bảy nguồn nên publish ra `partial; nguồn lỗi: topcv`. Đổi ví dụ nguồn chạy tay sang `linkedin`, thêm `topcv` vào danh sách nguồn của test CLI.

## Đợt 4: trang rỗng giữa listing (2026-11-18, #318)

Lý do: `daily-2026-11-18.log` có `topcv listed=2169 complete=False … error: met 2169 of 2502 listed jobs`; snapshot chốt `partial; nguồn lỗi: topcv`. Trang 18–44 nhiều lần rỗng rồi có tin khi tải lại; trang 45 rỗng cả `EMPTY_PAGE_TRIES` lần nên hành vi 13 (trang rỗng 3 lần liền là hết listing) dừng lượt khi còn khoảng 7 trang.

Hành vi 13 đổi: trang vẫn rỗng được để lại và thử lại sau. RED/GREEN của thay đổi ghi trong `specs/318-topcv-thu-lai-trang-trong/tdd.md`. Test của hành vi 13 (`test_topcv_empty_page_is_fetched_again_before_ending`) không sửa và vẫn xanh: không có tổng trên tiêu đề, trang 3 rỗng là đuôi listing, không có trang rỗng kẹp giữa nên không có vòng thử lại.

`python -m pytest tests -q -p no:cacheprovider` → 82 passed, 9 skipped.

Cùng ngày, #318 đợt 2: `fetch()` của trang listing chờ số thẻ đứng yên (`wait_for_cards`) thay cho `select(..., timeout=6)`, trang thiếu thẻ được tải lại, trang rỗng/thiếu được lưu HTML chẩn đoán. Test cũ của #302 không sửa, vẫn xanh: `python -m pytest tests -q -p no:cacheprovider` → 88 passed, 9 skipped.

## Đợt #102 (2026-11-19): θ có phiên bản, AC của issue này không đổi

Lý do: #102 đóng băng θ (`config/theta.toml`, `theta-1` = 0,3/0,1), thêm `snapshots.theta_version` (migration 0010) và `meta.thresholds.theta_version`, sửa file mà issue này từng đụng: `config/rules.toml`, `tests/core/test_ad10_rules_config.py`.
Giá trị θ không đổi nên số, nhóm và hành vi của issue này không đổi; test chỉ thêm `theta_version` vào ngưỡng hoặc đổi head migration mong đợi sang 0010. Riêng `tests/core/test_ad10_rules_config.py`: `rules.toml` không còn `theta_core`/`theta_common` nên `BASE` dùng `theta_version`, và các ca kiểm θ cũ (thiếu khóa, giá trị ngoài [0, 1], `theta_common > theta_core`) đã chuyển sang `tests/core/test_gh102_theta_dong_bang.py`, nay kiểm trên `config/theta.toml`. RED, GREEN và đột biến: `specs/102-dong-bang-theta/tdd.md`.

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `config/rules.toml`, `tests/core/test_ad10_rules_config.py`.

**Hành vi của issue này**: không đổi; không AC nào của #302 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt 2026-12-01 (#164)

Sửa code dùng chung theo #164 (kiểu làm việc: `job_posting_facts.work_model`, bốn số `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` của `stat_cells`, migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005). Hành vi của issue này không đổi, không AC nào đổi. Test "head duy nhất" và test cột của các file liên quan được cập nhật sang 0011 và cột mới. RED/GREEN của đợt này ở `specs/164-kieu-lam-viec/tdd.md`; toàn bộ test cũ của issue này vẫn xanh trong lần chạy toàn bộ cuối đợt.

## Đợt (2026-12-04): data lake của #362, #363

Lý do: `daily.sh` có thêm bước bronze sau nhịp một; `compose.scraper.yml` có thêm `lake`, `lake-init`; `pipeline.py` có action `bronze`. Bước crawl TopCV trong `scraper-browser` không đổi. Không đổi hành vi hay AC của issue này, nên không có RED mới.

- GREEN: `uv run pytest -q tests/deploy; cd scraper && python -m pytest tests -q` → 129 passed; 106 passed, 9 skipped.

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/rules.toml` (`config_version` thành `2026-12-07.1`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/core/test_ad10_rules_config.py`.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#391)

Lý do: #391 sửa file chung với issue này (`deploy.yml`, `vps-deploy.sh`, `daily.sh`, `compose.scraper.yml` hoặc `.env.example`) để thêm Airflow và gỡ lake MinIO. Hành vi và AC của issue này không đổi, nên không có RED mới. GREEN: `uv run pytest -q` → 2923 passed, 559 skipped. RED/GREEN: `specs/391-airflow-gcp/tdd.md`, đợt 2026-12-10.

## Đợt 2026-12-10 (#398)

Lý do: #398 sửa `haido_core/crawl/topcv.py`: `start` dùng `clear_profile` và `start_with_retry` (Chrome chậm thì thử lại tối đa 3 lần), crawl có `error` thì thoát 1. AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/398-chrome-khoi-dong-cham/tdd.md`. GREEN: `scraper: pytest tests` → 124 passed, 9 skipped.

## Đợt 2026-12-10 (#400)

Lý do: #400 sửa file chung với issue này (`deploy/daily.sh` thêm chế độ `step` cho DAG `haido_crawl` và đo RAM, `scraper/pipeline.py` thêm `crawl --strict`, `deploy/vps-deploy.sh` ghi `DOCKER_GID` và không tạo lại Airflow giữa lượt đêm, `deploy.yml` chép hai file crontab). Lượt `daily.sh` đầy đủ giữ nguyên thứ tự và lệnh. Hành vi và AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/400-crawl-tren-airflow/tdd.md`. GREEN: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped.
