# Feature Specification: TopCV chạy trong lượt đêm trên VPS

**Feature Branch**: `gh-302-topcv-tu-dong`

**Created**: 2026-11-16

**Status**: Code xong, test xanh. Image đã build trên VPS ngày 16/11; lượt thử đầu dừng sớm ở trang 15 (User Story 5), đã sửa; lượt thử lại thấy 2.294/2.293 tin, `complete=True`. Merge ngày 16/11 (PR #303). Đêm 17/11 TopCV crawl đủ (2.399 tin) nhưng ingest bỏ qua: thiếu trong danh sách nguồn tự động (User Story 6), đã sửa. Đêm 18/11 ingest có TopCV (8 lượt chạy) nhưng listing dừng ở trang rỗng 45 với 2.169/2.502 tin, snapshot chốt `partial`; hành vi trang rỗng của User Story 5 đổi trong #318. Cập nhật 2026-12-01 (#164): thêm kiểu làm việc (cột `work_model`, bốn số của `stat_cells` (NULL là chưa đo), migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005); hành vi và AC của issue này không đổi. Đợt 2026-12-07 (#115, review fixes): #115 sửa 1 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Đợt 2026-12-10 (#398): xoá `Singleton*` nay nằm trong `clear_profile`, kèm xoá thư mục cache; Chrome không lên thì thử lại tối đa 3 lần; crawl có lỗi thì thoát 1. AC của issue này không đổi. Đợt 2026-12-10 (#400): hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#302](https://github.com/Dyuedu/HaiDoIT/issues/302) — Run TopCV in the nightly crawl on the VPS.

## Bối cảnh

Ngày 03/11 nhóm quyết định TopCV chỉ chạy tay trên máy có người ngồi (`deploy/topcv-manual.sh`), không tự động hoá cho tới khi TopCV trả lời thư xin phép. Ngày 16/11 người dùng bỏ quyết định đó và bỏ luật "bị chặn thì dừng" cho TopCV: TopCV chạy trong `daily.sh`, trong image `scraper-browser`. Thư xin phép vẫn chưa gửi.

Khi rà code có một lỗi độc lập: `main()` nạp toàn bộ URL trong `job_queue` vào file seen khi listing không thấy tin nào (ví dụ trang 1 bị chặn). `job_observations` khi đó ghi các tin cũ là "hôm nay vẫn thấy".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - File seen chỉ chứa tin hôm nay thấy (Priority: P1)

**Why this priority**: AC thứ nhất. Sai ở đây làm hỏng vòng đời tin của cả nguồn.

**Independent Test**: `test_topcv_blocked_first_page_writes_no_old_urls`.

**Acceptance Scenarios**:

1. **Given** `job_queue` có một URL cũ và trang listing 1 hiện kiểm tra Cloudflare, **When** `main()` chạy, **Then** file seen của `topcv` có `job_urls = []` và `listing_complete = false`.

---

### User Story 2 - Profile và hàng đợi giữ qua các đêm (Priority: P1)

**Why this priority**: AC thứ hai. Container `--rm` mất mọi thứ ngoài volume `/app/data`.

**Acceptance Scenarios**:

1. **Given** không đặt `TOPCV_DB` và `TOPCV_PROFILE_DIR`, **When** import `crawlers.topcv`, **Then** `DB_PATH` là `data/state/topcv_jobs.db` và `PROFILE_DIR` là đường dẫn tuyệt đối của `data/state/chrome_topcv_profile`.

---

### User Story 3 - Điều khiển TopCV từ pipeline (Priority: P1)

**Why this priority**: AC thứ ba và thứ tư.

**Acceptance Scenarios**:

1. **Given** listing có tin, **When** `topcv.py --skip-details`, **Then** không trang chi tiết nào được mở và listing vẫn `complete`.
2. **Given** listing có 3 tin chờ, **When** `topcv.py --limit 2`, **Then** mở đúng 2 trang chi tiết.
3. **Given** `pipeline.py crawl --sources topcv --skip-details --limit 5`, **When** chạy, **Then** topcv nhận `--skip-details --limit 5`.
4. **Given** Linux không có `DISPLAY`, **When** `run_crawler("topcv")`, **Then** lệnh bắt đầu bằng `xvfb-run` và timeout là 6 giờ.
5. **Given** có `DISPLAY`, hoặc nguồn là `momo`/`itviec`, **When** `run_crawler`, **Then** lệnh không bọc `xvfb-run`.

---

### User Story 4 - Image và lịch đêm (Priority: P1)

**Why this priority**: AC thứ năm, sáu, bảy.

**Acceptance Scenarios**:

1. **Given** `Dockerfile.browser`, **Then** có `google-chrome-stable`, `xvfb`, `CHROME_PATH`, `nodriver==` ghim, và vẫn `playwright==1.64.1`.
2. **Given** `compose.scraper.yml`, **Then** `scraper-browser` có `shm_size: 1g`.
3. **Given** `daily.sh`, **Then** bước trình duyệt là `--sources momo,itviec,topcv`.
4. **Given** `topcv-manual.sh`, **Then** không còn đặt `TOPCV_DB`.
5. README của scraper và `docs/permissions/topcv.md` không còn ghi TopCV chỉ chạy tay.

### User Story 5 - Trang rỗng tạm thời không làm lượt báo đủ (Priority: P1)

**Why this priority**: lượt thử trên VPS ngày 16/11 thấy 705 tin, ghi `complete=True`, trong khi tiêu đề trang ghi 2.293 việc làm. Trang 16 lúc đó rỗng; tải lại thì đủ 50 tin. Ghi đủ khi chưa đủ làm vòng đời coi khoảng 1.600 tin là đã gỡ. Thuộc AC thứ nhất của #302 (file seen đúng với hôm nay).

**Acceptance Scenarios**:

1. **Given** tiêu đề "Tuyển dụng 2.293 việc làm ...", **When** đọc tổng, **Then** được 2293; không có tiêu đề thì không có tổng.
2. **Given** trang 2 rỗng lần đầu rồi có tin, **When** crawler chạy, **Then** trang 2 được tải lại và tin của nó có trong file seen. *(Đổi 18/11, #318)* Trang rỗng `EMPTY_PAGE_TRIES` lần liền không còn là hết listing: nó được để lại và thử lại sau, xem `specs/318-topcv-thu-lai-trang-trong/spec.md`. Không có tổng trên tiêu đề thì `EMPTY_PAGES_IN_A_ROW` trang rỗng liền là hết listing.
3. **Given** tiêu đề ghi 100 tin mà listing hết sau 2 tin, **When** `main()` chạy, **Then** `listing_complete = false`, `error` có "met 2 of 100".
4. **Given** tiêu đề ghi 2 tin và listing thấy 2, **Then** `listing_complete = true`.

### User Story 6 - Ingest ghi quan sát của TopCV (Priority: P1)

**Why this priority**: đêm 17/11 crawler TopCV ghi `seen/2026-11-17/topcv.json` (2.399 tin, `complete=True`), nhưng ingest chỉ đọc 7 nguồn: `AUTO_SOURCES` trong `scraper/ingest.py` và `[sources].auto` trong `config/rules.toml` vẫn coi TopCV là nguồn chạy tay. 2.399 quan sát của ngày đó không vào `job_observations`. Thuộc AC thứ nhất của #302 (file seen là nguồn của quan sát hằng ngày).

**Acceptance Scenarios**:

1. **Given** lượt đêm có file seen của `topcv`, **When** `ingest.py` chạy với nguồn mặc định, **Then** TopCV nằm trong danh sách đọc.
2. **Given** `config/rules.toml`, **Then** `auto_sources` có `topcv` và trùng `AUTO_SOURCES` của scraper; lượt chạy TopCV ghi `mode = "auto"`; đêm TopCV chưa đủ thì snapshot chốt `partial`.
3. Nguồn ngoài danh sách (ví dụ `linkedin`) vẫn ghi `mode = "manual"`.

### Edge Cases

- Container lần trước bị kill: file `Singleton*` trong profile bị xoá trước khi mở Chrome (từ #398 cùng với thư mục cache, qua `clear_profile`).
- Listing bị chặn giữa chừng: lượt ghi các URL đã thấy với `complete = false`, rồi vẫn cào chi tiết các tin đang chờ, như bản chạy tay.
- Đêm đầu trên VPS hàng đợi rỗng: phải cào chi tiết toàn bộ tin, có thể chạm timeout 6 giờ. File seen đã ghi trước bước chi tiết nên quan sát của ngày không mất. Chép `topcv_jobs.db` từ máy local vào volume thì tránh được.
- Hàng đợi có tiêu đề `NULL`: log in chuỗi rỗng thay vì lỗi.

## Requirements *(mandatory)*

- **FR-001**: `main()` không dùng URL trong `job_queue` để ghi file seen.
- **FR-002**: `TOPCV_PROFILE_DIR` mặc định `data/state/chrome_topcv_profile`, tuyệt đối theo thư mục chạy.
- **FR-003**: `topcv.py` nhận `--skip-details` và `--limit N` (0 = không giới hạn).
- **FR-004**: `pipeline.py` truyền hai cờ trên cho nguồn `nodriver`; bọc `xvfb-run` khi Linux không có `DISPLAY`; topcv timeout `6 * 3600`.
- **FR-006**: Trang không có thẻ tin được tải lại tới `EMPTY_PAGE_TRIES` (3) lần; vẫn rỗng thì để lại thử sau (#318, từ 18/11). Hết listing với ít hơn `MIN_COVERAGE` (90%) tổng trên tiêu đề thì lượt chưa đủ, lý do ghi vào `error` của file seen.
- **FR-007**: `topcv` có trong `AUTO_SOURCES` của `scraper/ingest.py` và `[sources].auto` của `config/rules.toml`; `config_version` tăng lên `2026-11-17.1`.
- **FR-005**: Chrome mở với `--no-sandbox`, `--disable-setuid-sandbox`, `--disable-dev-shm-usage`, `--window-size=1920,1080`.

## Success Criteria *(mandatory)*

- **SC-001**: `cd scraper && python -m pytest tests -q` và `uv run pytest tests/deploy -q` xanh.
- **SC-002**: Đêm đầu sau khi build image, `daily-*.log` có `[topcv] OK` và dòng `topcv listed=… complete=True`.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.
