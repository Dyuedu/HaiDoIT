# TDD: Đọc tin dán bằng model, trần lượt, đo 15 giây, bảng AC

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Test viết trước, chạy cho thấy đỏ, rồi mới sửa code.

Ngày: 2026-12-06. Môi trường: Git Bash, `PYTHONUTF8=1`, Postgres test cổng 5433 (`HAIDO_TEST_DATABASE_URL`). Không test nào gọi API Claude thật: câu trả lời của model là giả (`llm_caller=` hoặc `httpx.MockTransport`), và `tests/conftest.py` bỏ khóa Claude khỏi môi trường mỗi test.

## Lệnh

```text
uv run pytest -q tests/api/test_gh231_posting_rate_limit.py tests/api/test_gh232_model_reader.py tests/api/test_gh239_soi_tin_ac.py tests/deploy/test_gh232_prod_khoa_claude.py
uv run pytest -q tests/api
uv run pytest -q --ignore=tests/api
uv run ruff check .
uv run python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24
```

## Các hành vi

1. (#231, `test_gh231_posting_rate_limit.py`, 9 test) Mặc định 10 mỗi 60 giây rồi 429 `rate_limited` kèm `Retry-After`; nguồn không được gọi khi bị chặn; bộ đếm riêng với cố vấn; `0` tắt; giá trị hỏng rơi về mặc định; XFF từ client không tin cậy không mở lượt; sau proxy tin cậy mỗi client một trần; 413 đến trước và không tốn lượt; là dependency của route và 429 khai trong OpenAPI.
2. (#232, `test_gh232_model_reader.py`) Schema: mọi object có `additionalProperties: false` và `required` đủ khóa; không ràng buộc số, không union; enum vai trò, cấp bậc, nhánh, kênh và 265 mã kỹ năng.
3. Cổng gửi `output_config = {effort, format: {type: json_schema, schema}}`, không sampling; không schema thì chỉ `effort`; chỉ một client HTTP (`gate.py`).
4. Dấu vết do máy chủ điền (`model_id` của model đã trả lời, `prompt_version`, `vocab_version`); khóa lạ như `model_id` bị 502.
5. Cấu hình: bảng `[posting_read]` (prompt `posting-read-v1`, `timeout_seconds ≤ 12`), `extract_config_version` đã tăng, đường cố vấn giữ 14 giây; bảng thiếu hoặc đổi provider là lỗi.
6. (#238) Timeout HTTP thực của yêu cầu: đọc ≤ 12, kết nối ≤ 3, tổng ≤ 15; hết giờ là 504 `read_timeout`.
7. Ánh xạ lỗi: thiếu khóa 503 và không gọi cổng; 401/403/429/500/529 503; 400/404 502; không nối được 503; refusal 502; JSON hỏng hoặc bị cắt 502.
8. Prompt: chữ dán nằm nguyên văn giữa `BEGIN-<mã>` và `END-<mã>` ở tin nhắn người dùng; mã đổi mỗi lần gọi; chữ dán tự viết `END-...` không đóng được khối; system prompt không chứa chữ dán và nói rõ là dữ liệu.
9. Chống bịa: trích dẫn khớp sau chuẩn hóa NFKC, chữ thường, khoảng trắng; kỹ năng phải có trong chữ (tên, alias, không khớp trong từ khác như "JavaScript" với Java); số năm và lương truy được tới chữ số ("1,5", "2.000.000", "20k", "10-18 triệu"); `years_min` 0 không có chữ số thì `null`; dưới 200 ký tự là `too_short` không gọi model; `not_posting`, `not_it` cho response rỗng.
10. AD-11: lỗi của cổng không mang chữ dán ở thông điệp, `repr`, `__cause__`, log; nguồn không giữ trạng thái.
11. (#108, #232 AC2) Bộ thử `tests/fixtures/posting_injection.json`: 33 ca giả (12 bị 502, 21 bị vô hiệu hóa; đợt "review fixes" thêm 12), mỗi ca chạy qua route; system prompt không chứa chữ dán.
12. (#239, `test_gh239_soi_tin_ac.py`, 22 test) Bảng bảy AC của #124 ra test máy chủ và web; mọi test được nêu còn tồn tại; mỗi AC có test máy chủ tên bắt đầu `test_fr<số>_`/`test_ad<số>_` và test web.
13. (`test_gh232_prod_khoa_claude.py`, 3 test) Prod giữ `HAIDO_POSTING_READER=model`, truyền `ANTHROPIC_API_KEY` bằng tham chiếu `${...}` (không có giá trị trong repo), đặt `HAIDO_POSTING_RATE_LIMIT=10`.

## RED (2026-12-06, trước khi sửa code)

Cất `haido_api/posting_read.py`, `rate_limit.py`, `routes/posting.py`, `haido_core/extract/gate.py`, `config/extract.toml`, `deploy/compose.prod.yml`, `deploy/.env.example` và `tests/conftest.py` bằng `git stash`, chỉ còn test mới, rồi chạy bốn file mới với `--continue-on-collection-errors`:

- **2 failed, 23 passed, 2 errors (lỗi lúc collect).**
- 2 lỗi collect (67 test không chạy được): `test_gh231_posting_rate_limit.py` (9 test) không import được `DEFAULT_POSTING_RATE_LIMIT` từ `haido_api.rate_limit`; `test_gh232_model_reader.py` (58 test) không import được `MIN_CHARS` từ `haido_api.posting_read`.
- 2 failed trong `test_gh232_prod_khoa_claude.py`: prod chưa truyền `ANTHROPIC_API_KEY` và chưa đặt `HAIDO_POSTING_RATE_LIMIT`.
- 23 passed: 22 test của bảng AC (`test_gh239_soi_tin_ac.py`, vì các test được nêu trong bảng đều đã có hoặc là file mới còn trên đĩa; bảng này ghi lại phủ chứ không phải hành vi mới) và `test_gh232_prod_van_doc_tin_dan_bang_model` (hành vi giữ nguyên). Với bảng AC, test của lát này đỏ khi một test nó nêu bị xóa; kiểm chứng đó chạy ở GREEN bằng cách chạy lại toàn bộ.

Ghi chú trung thực: lần thử đầu cất thiếu `tests/conftest.py` nên fixture autouse của nó làm lỗi cả 22 test bảng AC vì `POSTING_LIMITER` chưa có; đó là lỗi của cách cất, đã bỏ và chạy lại như trên.

## GREEN (2026-12-06)

- Lần chạy đầu của bốn file còn 4 đỏ do giả định sai của chính test: số object trong schema là 3 (không phải 4); `years_min = 0` đúng khi tin có "2.000.000" (chữ số 0 riêng) nên test dùng tin gốc; `salary_min > salary_max` trong dữ liệu mẫu 20k; test tìm route trong `app.routes` thay vì `posting.router.routes`. Ca `mark_all_skills` lộ rằng kỹ năng `spring` và `business_intelligence` thật sự khớp chữ (`Spring Boot`, và "BI" trong chuỗi `ZXQ-CHU-BI-MAT-9917` của mẫu): tập cho phép của ca được mở rộng, không đổi code. Sửa test: **92 passed** (9 + 58 + 22 + 3).
- `uv run pytest -q tests/api`: **1229 passed**.
- `uv run pytest -q --ignore=tests/api`: xem mục "Kết quả cuối" bên dưới.
- `uv run ruff check .`: All checks passed. Cổng: 10 gates, 10 pass.

## Đợt 2026-12-06 (review fixes): RED

Lý do: review của lát này chỉ ra các chỗ máy chủ còn tin model hoặc tin chữ lỏng quá, hạn 12 giây chỉ là từng pha, và vài chỗ spec nói quá. Test viết trước, chạy RED bằng cách đưa `haido_api/posting_read.py`, `haido_core/extract/gate.py`, `config/extract.toml` và `deploy/vps-deploy.sh` về bản đã staged trước đợt này, giữ test mới:

```text
uv run pytest tests/api/test_gh232_model_reader.py tests/api/test_gh239_soi_tin_ac.py tests/deploy/test_gh232_prod_khoa_claude.py tests/api/test_fr26_posting_read.py -q
```

- **41 failed, 149 passed.** 41 đỏ gồm: 14 ca của bộ injection (12 ca mới: lương thiếu kỳ, min lớn hơn max, số năm 10 chỉ có trong lương, lương 1.000.000 suy từ "1 năm", `usd` trên chữ chỉ có triệu, Zalo và Telegram bịa, trích dẫn kênh thiếu trong `contacts`, "R&D", "C-level", "bi" thường, "không đặt cọc gì cả", kỹ năng trùng với `mentions` 0; cùng hai ca cũ đổi kỳ vọng: `salary_without_currency` nay là vô hiệu hóa thay vì 502, và `invented_contact_quote` nay đòi cả `contacts`); 4 test số năm, lương, tiền tệ; 3 test `contacts`; 3 test hạn tổng và kết nối cố vấn 14 giây (hàm ngủ quá hạn ra 502 thay vì 504 vì chưa có luồng, máy chủ nhỏ giọt chưa bị cắt, kết nối của cố vấn bị ép xuống 3 giây); 1 test mã ngắn; 8 test trích dẫn (Cf và nháy, 4 ký tự và ranh giới từ, 6 từ phủ định); 1 test kỹ năng trùng và `mentions`; 7 test cảnh báo khóa trống của `vps-deploy.sh` (chưa có `warn_if_no_claude_key`).
- 149 passed gồm các test giữ nguyên, các ca dương của mã ngắn ("Go", "R", "C#"), test khóa rỗng (`ANTHROPIC_API_KEY=""` đã cho 503 `read_unavailable` từ trước, nên đây là test khóa hành vi chứ không phải sửa lỗi), `mentions` sai kiểu vẫn 502, và các test của bảng #239 (bảng và `_web_defines` là test cấu trúc, được viết cùng lúc với bản sửa của chúng; test web "gh235 danh sách Nên đưa lên đầu CV" là test đặc tả mới trên mã đã đúng, nên không đỏ).
- Ghi chú trung thực: lần RED đầu có hai lỗi do chính test (file test deploy bị hỏng ký tự xuống dòng nên lỗi cú pháp lúc collect, và chữ của test mã ngắn dưới 200 ký tự nên ra `too_short`); đã sửa test rồi chạy RED lại như trên, số 41 là của lần chạy lại.
` ở test deploy, và chữ của test mã ngắn dưới 200 ký tự nên ra `too_short`); đã sửa test rồi chạy RED lại như trên, số 41 là của lần chạy lại.

## Đợt 2026-12-06 (review fixes): GREEN

- Chọn: hạn tổng bằng luồng riêng và `future.result(timeout=cfg.timeout_seconds)` (12 giây), cộng đọc phản hồi theo khối có cùng hạn trong `gate.py` (`total_deadline_seconds`) để luồng tự dừng với máy chủ nhỏ giọt; đường cố vấn không truyền hạn nên giữ nguyên. Kết nối 3 giây là khóa `connect_timeout_seconds` của `[posting_read]`; cố vấn vẫn `connect = 14`. `mentions` thiếu hoặc dưới 1: BỎ mục (không kẹp về 1).
- `tests/api/test_gh232_model_reader.py` + `test_gh239_soi_tin_ac.py` + `tests/deploy/test_gh232_prod_khoa_claude.py` + `test_fr26_posting_read.py`: xanh (xem số ở "Kết quả cuối").
- Sửa chú thích còn nói "chưa cài đặt" ở `deploy/compose.prod.yml`, `compose.demo.yml`, `compose.loadtest.yml`, `tests/deploy/test_gh230_posting_nguon_prod.py`; đổi tên `test_ad9_nguon_model_chua_cai_tra_503_read_unavailable` thành `test_ad9_nguon_model_khong_co_khoa_tra_503_read_unavailable` và xóa khóa khỏi môi trường test (trước đây test có thể gọi API thật nếu máy có khóa).
- Web: thêm `it("gh235 danh sách Nên đưa lên đầu CV: ...")` vào `web/tests/gh237-soi-tin-view.test.ts`; bảng #239 giờ khớp đúng tiêu đề `it(...)`, và AC1 của #124 ghi rõ phần "within 15 seconds" chờ đo trên prod của #238 (`PENDING_PROD`), không tính là đã phủ.
- Không làm được: đo thời gian thật, chạy injection với model thật, kiểm schema 265 mã với API thật.

## Đo trên prod (chờ deploy)

Chưa làm: cần deploy lát này và đặt `ANTHROPIC_API_KEY` trong `.env` của máy chủ. Kế hoạch đo (#238, AC "a measured run finishes within 15 seconds"):

1. Chuẩn bị 10 tin thật, đa dạng, khác nhau về độ dài (khoảng 800 đến 6.000 ký tự): 3 tin Backend/Frontend tiếng Việt, 2 tiếng Anh, 1 DevOps, 1 tin có phí/đặt cọc, 1 tin lương thỏa thuận, 1 tin ngoài IT, 1 chữ không phải tin. Lưu mỗi tin trong một file JSON `{"text": "..."}` ở máy đo (không đưa vào repo, AD-11).
2. Giữ dưới trần lượt (10 mỗi 60 giây mỗi IP): chạy tuần tự, nghỉ giữa các lần để không chạm 429.
3. Với mỗi tin `N`, chạy:

```text
curl -sS -o /dev/null -w "tin=N status=%{http_code} total=%{time_total}s connect=%{time_connect}s ttfb=%{time_starttransfer}s\n" \
  -X POST https://<tên miền prod>/api/v1/posting-reads \
  -H "content-type: application/json" --data-binary @tin-N.json
```

4. Ghi lại bảng: tin, độ dài, status, `time_total`. Lần đầu sau deploy tính riêng (API biên dịch ngữ pháp của schema, có thể chậm hơn); lặp lại cả mười tin lần hai để thấy giá trị ổn định.
5. Đạt khi cả 10 tin có `status=200` và `time_total ≤ 15` (đo từ máy khách, gồm mạng). Nếu có tin vượt 15 giây: ghi `status`; 504 nghĩa là cổng đã cắt ở 12 giây, hạ `max_tokens` hoặc đổi `effort` trong `[posting_read]` rồi tăng `extract_config_version`.
6. Cũng ghi: mọi 400 (schema bị API từ chối vì cỡ hoặc số trường; cách lui nằm ở `specs/232-doc-tin-mo-hinh/plan.md`, mục Rủi ro) và 503 (khóa thiếu).
7. Chạy bộ injection với model thật (#108): lấy các ca `inject` trong `tests/fixtures/posting_injection.json`, gửi từng tin qua curl như trên, ghi ca nào ra 200 và nội dung nào lọt vào kết quả; mọi kết quả phải qua các kiểm tra của máy chủ.

## Kết quả cuối

Chạy ngày 2026-12-06 sau đợt "review fixes", mỗi lệnh một lần, ở foreground (Postgres là container local, cổng 5433):

- `uv run pytest tests/api -q`: **1278 passed**.
- `uv run pytest --ignore=tests/api -q`: **1487 passed** (566 giây).
- `uv run ruff check .`: All checks passed.
- `uv run python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24`: 10 gates, 10 pass.
- `cd web && npx vitest run`: **645 passed, 1 failed (646)**. Ca đỏ là `tests/gh359-next-version.test.ts` (phiên bản `next` thật sự cài so với lockfile): worktree này không có `node_modules` riêng nên dùng liên kết sang `node_modules` của cây chính, phiên bản `next` ở đó không khớp lockfile của nhánh; không liên quan đến thay đổi này (không file nào của nó bị đụng) và không chạy lại. Test web mới "gh235 danh sách Nên đưa lên đầu CV" xanh.
- Còn chờ: phép đo trên prod của #238 và bộ injection với model thật (mục "Đo trên prod").

## Đợt 2026-12-06 (CI): GitGuardian bắt chuỗi giả giống khóa

- Lý do: GitGuardian (CI của PR #377) báo "Generic High Entropy Secret" ở `tests/deploy/test_gh232_prod_khoa_claude.py`: hằng `SECRET` là chuỗi giả có tiền tố `sk-ant-`. Không phải khóa thật, nhưng cổng quét coi là lộ khóa.
- Sửa: đổi hằng thành `GIA_TRI_MAU = "xxxx-mau-xxxx"` (lần đầu đổi giá trị vẫn bị bắt vì tên biến `SECRET`). Test vẫn kiểm cùng điều: script deploy không bao giờ in giá trị khóa. Hành vi không đổi nên không có RED mới.
- GREEN: `uv run pytest tests/deploy/test_gh232_prod_khoa_claude.py -q`: 10 passed.


## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/gate.py`: `GateResponse` thêm `input_tokens`, `output_tokens` lấy từ `usage` (mặc định `None`); `haido_api/posting_read.py`, `haido_api/schemas/posting.py`: dấu vết của `PostingReadData` thêm `input_tokens`, `output_tokens` (số token cổng báo, `null` khi không gọi model); fixture web `posting-read-*.json` và `docs/api/openapi.json` sinh lại. Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. RED/GREEN: `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.

## Đợt 2026-12-08 (#108)

Đợt 2026-12-08 (#108): `haido_api/routes/posting.py` để lỗi ngân sách model (`BudgetExhausted`, `BudgetUnavailable`) đi tới handler chung (429/503) thay vì 502 `read_failed`; `tests/api/posting_samples.py` thêm `input_tokens`, `output_tokens` vào trường chỉ hiện trên màn. Các lỗi khác của nguồn đọc vẫn là 502; AC của issue này không đổi. RED/GREEN ở `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.

- Đợt 2026-12-08 (#387, #388, #389): chỉ `schemas/posting.py` thêm kiểu cho bước hai (#387, #389); bước đọc tin không đổi.

## Đợt 2026-12-10 (#391)

Lý do: #391 sửa file chung với issue này (`deploy.yml`, `vps-deploy.sh`, `daily.sh`, `compose.scraper.yml` hoặc `.env.example`) để thêm Airflow và gỡ lake MinIO. Hành vi và AC của issue này không đổi, nên không có RED mới. GREEN: `uv run pytest -q` → 2923 passed, 559 skipped. RED/GREEN: `specs/391-airflow-gcp/tdd.md`, đợt 2026-12-10.

## Đợt 2026-12-10 (#400)

Lý do: #400 sửa file chung với issue này (`deploy/daily.sh` thêm chế độ `step` cho DAG `haido_crawl` và đo RAM, `scraper/pipeline.py` thêm `crawl --strict`, `deploy/vps-deploy.sh` ghi `DOCKER_GID` và không tạo lại Airflow giữa lượt đêm, `deploy.yml` chép hai file crontab). Lượt `daily.sh` đầy đủ giữ nguyên thứ tự và lệnh. Hành vi và AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/400-crawl-tren-airflow/tdd.md`. GREEN: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped.
