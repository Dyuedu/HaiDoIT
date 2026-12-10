# TDD: Bật deploy

Một hành vi một test. Assert trên nội dung workflow và file compose, không gọi VPS.

Lệnh:

```text
uv run pytest tests/deploy/test_gh262_bat_deploy.py -q
```

RED: 5 failed, 1 passed. Test project name đã xanh vì `compose.prod.yml` vốn có `name: haido-prod`. Bốn test kia đỏ vì workflow chưa có đường dẫn, `scp`, Alembic và cổng localhost.

GREEN: `uv run pytest tests/deploy/test_gh262_bat_deploy.py tests/deploy/test_compose_ad1_ad15.py tests/deploy/test_gh162_ban_do_doc_snapshot_that.py -q` → 16 passed.

## Đợt 2 — 2026-11-10: web trong mạng proxy

Lý do: trên VPS, web đang ở mạng `haido-edge` của Nginx Proxy Manager và `haidoit.io.vn` trả 200. `compose.prod.yml` trên `main` chưa khai mạng này, nên bật `DEPLOY_ENABLED` lúc đó sẽ cắt web khỏi proxy.

Lệnh:

```text
uv run pytest tests/deploy/test_proxy_npm.py -q
```

Các hành vi:

1. Proxy là project `haido-proxy`, cổng 80 và 443 mở, cổng 81 chỉ `127.0.0.1`, mạng ngoài `haido-edge`.
2. `web` vào `default` và `edge`. `api` không vào `edge`.
3. Script deploy tạo `haido-edge` trước `up -d --remove-orphans`.

RED (chạy với `compose.prod.yml` và `deploy.yml` của `main`): 2 failed, 1 passed. Test 1 xanh vì `compose.proxy.yml` là file mới. Test 2 lỗi `KeyError: 'networks'`, test 3 lỗi vì không thấy `docker network create haido-edge`.

GREEN: `uv run pytest tests/deploy -q` → 21 passed.

## Đợt 3 — 2026-11-10: script VPS lỗi cú pháp

Lý do: run 42851541091 (lần deploy thật đầu tiên sau khi bật `DEPLOY_ENABLED`) đỏ ở bước Deploy với `bash: line 52: unexpected EOF while looking for matching "`. Test cũ chỉ so chữ trong `deploy.yml` nên không bắt được. Dựng lại heredoc như Actions bung ra rồi `bash -n` cho đúng lỗi ở dòng 52.

Lệnh:

```text
uv run pytest tests/deploy -q
```

Các hành vi:

1. Bước Deploy không còn `<<EOF`, gửi `deploy/vps-deploy.sh` qua `bash -se`, token lấy `${GHCR_PULL_TOKEN:-$GITHUB_TOKEN}`.
2. `deploy/vps-deploy.sh` qua `bash -n`.
3. `resolve_db_url` trả đúng URL với nháy kép, nháy đơn, CRLF, và khi suy từ `DATABASE_URL` dạng `postgresql://`, `postgres://`, `postgresql+psycopg://`.
4. Thiếu cả hai khóa thì trả mã khác 0, báo "Không suy ra được URL kho", không in gì ra stdout.
5. Các test thứ tự cũ (Alembic trước `up`, tạo `haido-edge` trước `up`, kiểm hai cổng sau `up`) đọc script mới.

RED: 12 failed, 18 passed. Script chưa có nên mọi test đọc nó đều đỏ; test workflow đỏ vì còn heredoc.

GREEN: 30 passed.

Chạy thử bước Deploy trên máy với `ssh`, `docker`, `curl` giả ghi lại lệnh: thứ tự login → pull → logout → alembic → tạo mạng → up → ps → prune → hai cổng. Token có dấu cách và `$` tới `docker login` qua stdin nguyên vẹn. Cho `compose run` trả 3 thì script dừng với mã 3 và không có `up`.

## Đợt 4 — 2026-11-11: image kho trong deploy (#273)

Lý do: bản đồ production trống vì image kho build tay trên VPS từ code cũ, không ghi `stat_sources`. #273 cho workflow build image kho cùng commit. Thay đổi chạm `deploy.yml` và `vps-deploy.sh` của issue này.

Test mới ở `tests/deploy/test_gh273_image_kho.py`; nhật ký RED/GREEN đầy đủ ở `specs/273-image-kho-trong-deploy/tdd.md`. Các test cũ của #262 (`test_gh262_bat_deploy.py`, `test_gh262_vps_script.py`, `test_proxy_npm.py`) không phải sửa và vẫn xanh: thứ tự Alembic → tạo mạng → `up` → kiểm hai cổng giữ nguyên, lệnh `docker pull` image kho chen trước `docker logout`.

GREEN: `uv run pytest tests/deploy -q` → 38 passed.

## Đợt 2026-11-17 (#166, đợt 2 theo review): file dùng chung đổi lần nữa, AC của issue này không đổi

Lý do: #166 đợt 2 (cỡ mẫu `skill_count` của `skill_rate`, `mentioned` theo mọi cấp, `data.level`, prod chọn nguồn `stat`) sửa thêm `deploy/compose.prod.yml` (thêm `HAIDO_MARKET_SOURCE_SKILL_ROLES: stat` vào môi trường dịch vụ `api`). Workflow, `vps-deploy.sh`, mạng, cổng và kiểm sức khỏe không đổi; test `test_gh262_*` không đổi.

- RED: không có, vì không có hành vi nào của issue này đổi. RED của #166 đợt 2 nằm ở `specs/166-hinh-ky-nang-theo-vai-tro/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx166_test`, không skip) → 1538 passed; `cd web && npx vitest run` → 22 files, 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

## Đợt #309 (2026-11-17): compose.prod đặt `stat` cho mọi nguồn

Lý do: `deploy/compose.prod.yml` thiếu `HAIDO_MARKET_SOURCE_SKILL_RATES` và `HAIDO_MARKET_SOURCE_LEARNING_PATH`, nên prod phục vụ số giả của hai phép này. #309 thêm hai dòng `stat` và test `tests/deploy/test_gh309_prod_khong_doc_du_lieu_gia.py` sinh từ `SOURCE_ENV`. Hành vi và AC của issue này không đổi; test cũ của nó vẫn xanh.

- RED: test mới của #309, `3 failed, 8 passed` (thiếu `skill_rates`, `learning_path`).
- GREEN: `tests/deploy` 75 passed.

## Đợt 2026-11-17 (#151, #106, #103): file dùng chung đổi, AC của issue này không đổi

Lý do: tỷ lệ kỹ năng thật (#151), phép 2 `select_cell` (#106) và ràng buộc lớp đọc (#103) sửa file mà issue này từng đụng:

  - `deploy/compose.prod.yml` (thêm `HAIDO_MARKET_SOURCE_SKILL_RATES: stat`);

Hành vi và AC của issue này không đổi: thay đổi chỉ thêm (phương thức `skill_rates` thật, trường `order` có mặc định, một biến môi trường ở prod, một đoạn tài liệu); `city_shares`, `newcomer_roles`, `learning_path`, `skill_roles` của `StatMarket` giữ nguyên. Chi tiết: `specs/151-ty-le-ky-nang-that/plan.md`.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #151, #106, #103 nằm ở `specs/151-ty-le-ky-nang-that/tdd.md`, `specs/106-chon-o-quay-ve/tdd.md`, `specs/103-api-doc-ty-le-that/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx151_test`, không skip) → 1580 passed; `cd web && npx vitest run` → 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

Cập nhật sau review (đợt 2, 2026-11-17): trong `StatMarket` chỉ `skill_rates` đổi thêm (404 khi ô không có hàng tỷ lệ, `n_scanned` nhất quán, chữ nhãn); hành vi và AC của issue này vẫn không đổi. RED và GREEN: `specs/151-ty-le-ky-nang-that/tdd.md` đợt 2.

## Đợt 5 — 2026-11-19: deploy xóa tag image cũ

Lý do: kiểm VPS sáng 2026-11-19 thấy đĩa 33 GB đầy 94% (còn 1,9 GB), 87 image, gần hết là tag `sha-*` cũ của api, web, kho. Dòng `docker image prune -f --filter until=168h` chỉ xóa image dangling nên không gỡ được chúng. Đã dọn tay một lần (còn 13 GB trống); đợt này để deploy tự dọn. Không có issue riêng; người dùng yêu cầu sửa thẳng.

Lệnh:

```text
uv run pytest tests/deploy/test_gh262_don_tag_cu.py -q
```

Các hành vi:

1. Giữ 2 tag `sha-*` mới nhất, in các tag còn lại.
2. Tag đang deploy không bị in dù cũ hơn (rollback).
3. Tag không phải `sha-*` bị bỏ qua và không đếm.
4. Ít hơn hoặc bằng 2 tag thì không in gì.
5. Deploy khỏe: `docker rmi` đúng `sha-old1`, `sha-old2` của cả ba image.
6. Deploy hỏng: không có `docker rmi`.
7. `docker rmi` lỗi: deploy vẫn trả 0.

RED: 6 failed, 1 passed. `stale_tags` chưa có nên bốn test hàm đỏ; script chưa gọi `rmi` nên hai test chạy cả script đỏ. Test "deploy hỏng thì không xóa" xanh sẵn vì script cũ không xóa tag nào.

Lần chạy đầu sau khi sửa: 1 failed (hành vi 2). Trên Windows Python ghi stdin bằng CRLF nên tag thành `sha-b
`, không khớp tag cần giữ. Thêm bỏ CR cuối dòng trong `stale_tags`, như `env_value` đã làm.

GREEN: `uv run pytest tests/deploy -q` → 84 passed. `uv run pytest -q --ignore=tests/deploy` → 1240 passed, 280 skipped.

Chạy thử trên VPS: nạp script mới với `HAIDO_DEPLOY_LIB_ONLY=1`, đưa `docker images <repo>` thật qua `stale_tags 2 sha-5e4d9e6…`: mỗi image còn 2 tag nên không in tag nào, và `docker images` liệt kê mới trước như hàm giả định.

## Đợt #168 (2026-11-17): file dùng chung đổi, AC của issue này không đổi

Lý do: #168 cài `StatMarket.skill_roles` đọc `stat_skill_rates` (số thật cho `skill-roles`), sửa file mà issue này từng đụng: `deploy/compose.prod.yml`.
Hành vi và AC của issue này không đổi; thay đổi chỉ thêm phương thức `skill_roles` thật và chữ mô tả. RED, GREEN và mutation: `specs/168-ky-nang-vai-tro-that/tdd.md`.

## Đợt 6 — 2026-11-19: thứ tự theo lịch sử deploy, không theo CreatedAt

Lý do: lần deploy đầu có đợt 5 (PR #320, run 44445036102) xanh nhưng api và kho vẫn còn 3 tag. `docker images` của cả ba tag cùng `CreatedAt` `2026-11-17 13:43:23` vì image build lại được, nên thứ tự trả về tùy ý: tag mới `sha-66c8087` đứng cuối, hai tag cũ lọt vào "2 mới nhất". Không xóa nhầm (tag đang deploy được giữ), nhưng không dọn được. Lần chạy thử ở đợt 5 không lộ vì lúc đó mỗi image chỉ còn 2 tag.

Sửa: deploy khỏe thì thêm tag vào `.deploy-history`. `kept_tags` lấy 2 tag gần nhất không trùng trong file đó; chưa đủ 2 thì không dọn. `stale_tags` chỉ lọc tag `sha-*` ngoài tập giữ.

Các hành vi (thay hành vi 1, 2, 4 của đợt 5):

1. `stale_tags sha-new sha-prev` in các tag `sha-*` còn lại, thứ tự vào bất kỳ.
2. Tag không phải `sha-*` bị bỏ qua.
3. `kept_tags` với lịch sử `a, b, c` in `c, b`.
4. Lịch sử `a, b, a` (rollback) in `a, b`.
5. Lịch sử một dòng hoặc không có file: không in gì.
6. Deploy khỏe, `docker images` trả `sha-old1, sha-prev, sha-old2, sha-new`: xóa `old1`, `old2` của ba image, lịch sử thành `sha-prev, sha-new`.
7. Chưa có lịch sử: không `rmi`, lịch sử thành `sha-new`.
8. Deploy hỏng: không `rmi`, lịch sử không đổi.
9. `rmi` lỗi: deploy vẫn trả 0.

RED (test mới, script của đợt 5): 7 failed, 2 passed. `kept_tags` chưa có; `stale_tags` còn nhận số tag giữ ở tham số đầu; deploy không ghi lịch sử và dọn theo thứ tự `docker images`. Hai test xanh sẵn là deploy hỏng và `rmi` lỗi.

GREEN: `uv run pytest tests/deploy -q` → 86 passed; `uv run ruff check .` sạch; `bash -n deploy/vps-deploy.sh` qua.

Chạy thử trên VPS, chỉ đọc (script qua stdin, không ghi file): giả lập lịch sử `sha-66c8087…, sha-NEXT`, `stale_tags` in đúng `api` và `warehouse` `sha-5c49037…`, `sha-5e4d9e6…`, `web` `sha-5e4d9e6…`. VPS có `tac` và `awk`.

Trên VPS chưa có `.deploy-history`, nên lần deploy đầu có bản này chỉ ghi tag mới và chưa dọn; từ lần deploy thứ hai thì dọn.

## Đợt #216 (2026-11-25): lộ trình thật trong StatMarket

Lý do: sửa file mà issue này từng đụng (trong số `stat_market.py`, `check_gates.py`, `envelope-meta.md`, `compose.prod.yml`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/216-lo-trinh-that/tdd.md`.

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `deploy/compose.prod.yml`.

**Hành vi của issue này**: không đổi; không AC nào của #262 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `deploy/compose.prod.yml`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt (2026-12-04): data lake của #362, #363

Lý do: `deploy/vps-deploy.sh` có thêm `start_lake` (gọi sau `compose.prod.yml ps`, thiếu `lake.env` thì bỏ qua, lỗi không làm hỏng deploy); `deploy.yml` chép thêm `lake-init.sh`, `lake-policy.json`, `lake.env.example`. Không đổi hành vi hay AC của issue này, nên không có RED mới.

- GREEN: `uv run pytest -q tests/deploy` → 129 passed.

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `pyproject.toml` bỏ `_bmad-output` khỏi ruff exclude; `.dockerignore` bỏ dòng `_bmad-output/`; `deploy.yml` bỏ `haido_pipeline/**` khỏi bộ lọc đường dẫn. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`openapi.json`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-10 (#391)

Lý do: deploy thêm image Airflow và bước chép file Airflow. `test_gh262_don_tag_cu.py` thêm `ghcr.io/dyuedu/haidoit-airflow` vào danh sách repo được dọn tag. RED: `test_gh391_airflow.py` (`test_vps_keo_va_don_image_airflow`, ba test `deploy_airflow`) đỏ trước khi sửa `vps-deploy.sh`. GREEN: `uv run pytest -q tests/deploy` → 152 passed. RED/GREEN: `specs/391-airflow-gcp/tdd.md`, đợt 2026-12-10.

## Đợt 2026-12-10 (#400)

Lý do: #400 sửa file chung với issue này (`deploy/daily.sh` thêm chế độ `step` cho DAG `haido_crawl` và đo RAM, `scraper/pipeline.py` thêm `crawl --strict`, `deploy/vps-deploy.sh` ghi `DOCKER_GID` và không tạo lại Airflow giữa lượt đêm, `deploy.yml` chép hai file crontab). Lượt `daily.sh` đầy đủ giữ nguyên thứ tự và lệnh. Hành vi và AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/400-crawl-tren-airflow/tdd.md`. GREEN: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped.
