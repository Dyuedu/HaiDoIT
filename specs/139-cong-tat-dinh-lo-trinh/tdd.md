# TDD: Cổng tất định cho thứ tự lộ trình

Theo `docs/templates/test-driven-tdd/test-driven-development.md`.

Mỗi test một hành vi. Test phép 8 không mạng, không cơ sở dữ liệu. Test cổng dựng cây thư mục tạm có `registry.py` thật.

Lệnh:

```text
uv run pytest -q tests/domain/test_fr22_order_path.py tests/tools/test_fr22_tat_dinh.py
HAIDO_TEST_DATABASE_URL=postgresql+psycopg://<user>:<mật khẩu local>@127.0.0.1:5433/tst139_test uv run pytest -q
uv run ruff check .
python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22
```

## Các hành vi

`tests/domain/test_fr22_order_path.py` (30 ca):

1. Đồ thị mẫu 12 nút cho đúng thứ tự tính tay (có hòa chặng, nhóm, tỷ lệ; `unused` bị loại; `helm` khai báo chặng 1 nhưng đứng cuối vì cạnh).
2. Xáo `gaps`, `edges`, `skills` (25 hạt giống và đảo ngược) không đổi kết quả; khoảng trống lặp không đổi kết quả.
3. Kéo tổ tiên bắc cầu và chỉ tổ tiên; khoảng trống không tổ tiên; khoảng trống rỗng.
4. Bốn tầng, mỗi tầng một test: chặng; nhóm cốt lõi, thường gặp, hiếm; tỷ lệ lớn trước; mã A–Z.
5. Cạnh thắng chặng khai báo.
6. Vòng ngoài tập được kéo vào bị bỏ qua.
7. Một yêu cầu trả `tuple` mã; lô (`list` và `tuple`) trả `tuple` cùng độ dài; lô rỗng; không đổi đầu vào.
8. Đầu vào sai (13 ca): khoảng trống lạ, cạnh lạ hai đầu, mã lặp, vòng và tự vòng, `rate` NaN, vô cực, âm, trên 1, `stage` 0 và âm, `band` không phải `SkillBand`; lỗi là `PathOrderError`, là `ValueError`; một yêu cầu sai trong lô thì cả lô lỗi.
9. `determinism`: ba tiến trình `PYTHONHASHSEED` 0, 1, 2 in cùng kết quả.

`tests/tools/test_fr22_tat_dinh.py` (12 ca): 4 ca hoãn cũ giữ nguyên (không có `path_order.py`: SKIP khi sổ hợp lệ; FAIL khi quá hạn, sai URL, thiếu sổ); thêm:

10. Bản giả `order_path` trả lại đầu vào phải FAIL (thay cho `test_fr22_with_order_path_function_passes`, cũ khẳng định PASS với đúng bản giả này).
11. Bản chỉ trả theo thứ tự `gaps` (phụ thuộc thứ tự đầu vào) phải FAIL.
12. Bản thật chép sang thư mục tạm PASS, chi tiết nêu 2026-12-13 và #139.
13. Mục hoãn quá hạn FAIL; thiếu mục FAIL.
14. Trên repo thật: PASS, chi tiết nêu #139 và 2026-12-13; sổ hoãn thật chỉ giữ hạn 2026-12-13; `ci.yml` có `FR-22` trong `--require`.

## RED (2026-11-16)

Viết hai file test trước khi có `path_order.py`.

- `uv run pytest -q tests/domain/test_fr22_order_path.py` → 1 error lúc thu thập: `ModuleNotFoundError: No module named 'haido_core.domain.path_order'` (không chạy được ca nào; 30 ca sẽ chạy sau khi có module).
- `uv run pytest -q tests/tools/test_fr22_tat_dinh.py` → 9 failed, 4 passed. Lý do: cổng cũ chỉ kiểm file có mặt, nên bản giả (trả lại đầu vào) được PASS thay vì FAIL; `path_order.py` thật không tồn tại để chép sang thư mục tạm; sổ hoãn thật còn mục `FR-22` hạn 2026-11-22 và real repo vẫn SKIP; `ci.yml` chưa có `FR-22`. 4 ca passed là bốn ca hoãn cũ.

(Lúc đó sổ hoãn dự định đặt tên mục là `FR-22/signals`; xem "Điều chỉnh" bên dưới.)

## GREEN

Thêm `haido_core/domain/path_order.py` (class `PathOrderer`), viết lại `gate_fr22_tat_dinh`, sửa `deferred.json` và `ci.yml`.

- `uv run pytest -q tests/domain/test_fr22_order_path.py tests/tools/test_fr22_tat_dinh.py tests/domain/test_ad2_registry.py` → 57 passed.
- Cổng `AD-2` đỏ ở lần đầu vì tôi để thêm một hàm `order_path` ở mức module (hai thân hàm cho phép 8). Bỏ hàm đó, cổng gọi `PathOrderer().order_path` (vẫn nhận hàm `order_path` ở mức module cho bản giả). AD-2 xanh.
- Điều chỉnh: lần chạy đầy đủ đầu tiên có một ca đỏ ở `tests/tools/test_ad11_ad21_rieng_tu.py` (`set(data) == {"FR-24", "FR-22"}`) vì tôi đã đổi tên mục thành `FR-22/signals`. Giữ nguyên khóa `FR-22`, đổi hạn sang 2026-12-13 và ghi chú AC2: không đụng test AD-11 và dòng FR-24 mà #138 sửa song song. Sửa test cổng tương ứng, bỏ một ca dư (PASS không phụ thuộc hạn cũ: nay cùng một mục).
- Kết quả cuối: xem "Kiểm cuối".

## Kiểm đột biến (2026-11-16)

Phá từng chỗ của `path_order.py`, chạy hai file test, khôi phục đúng nguyên byte (so băm MD5) sau mỗi ca.

| Đột biến | Kết quả |
|---|---|
| Bỏ tầng 1 (chặng cố định 0) | 9 failed |
| Bỏ tầng 2 (nhóm cố định 0) | 9 failed |
| Đảo tầng 3 (tỷ lệ nhỏ trước) | 9 failed |
| Đảo hạng nhóm (hiếm trước cốt lõi) | 9 failed |
| Tầng 4 theo `hash(skill_id)` thay vì mã (phụ thuộc hạt giống băm) | 9 failed (hai lần chạy) |
| Bỏ kéo tổ tiên | 14 failed |
| Bỏ cạnh trong Kahn (bậc vào cố định 0) | 11 failed |
| Duyệt `set` thay hàng đợi ưu tiên | 11 failed |

Ghi chú:

- Đột biến "tầng 4 = hằng 0" sống sót (42 passed): không phải lỗ hổng test mà là đột biến tương đương, vì hàng đợi lưu `(khóa, mã)` và mã trong tuple cũng quyết định khi khóa hòa. Thay bằng đột biến `hash(skill_id)`, bị bắt.
- Một đột biến thứ ba lúc đầu ("bỏ trừ bậc vào": `waiting[child] = 0`) làm vòng lặp không dừng khi gặp test vòng, nên pytest treo thay vì đỏ. Tôi đã dừng nó và khôi phục file; bộ đột biến dùng `waiting = {node: 0}` (không treo) thay cho nó. Không để file sao lưu nào lại.

## Kiểm cuối (2026-11-16)

- `uv run pytest -q` với Postgres local, DB riêng `tst139_test` (đã xóa sau khi xong) → 1271 passed, 0 failed, 0 skipped.
- `uv run ruff check .` → sạch.
- `python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22` → `[v] FR-22 Order path determinism PASS`; tổng 10 cổng: 9 pass, 1 skip (FR-24, của #138), 0 fail. Cổng FR-22 chạy khoảng 0,2 giây.
- `alembic heads` → `0008_haido_fact_city (head)`, không đổi.
- Ghi chú đã sửa ở đợt 2: lúc đầu tôi ghi rằng `test_ad2_cong_tren_repo_that` cần `PYTHONUTF8=1`. Nguyên nhân thật có từ trước đợt này: `main()` của cổng `print` chi tiết FAIL có tiếng Việt qua ống `cp1252` thì ném `UnicodeEncodeError` (mã thoát vẫn là 1). Đợt 2 đã sửa trong `main()` (xem bên dưới).

---

# Đợt 2 (2026-11-16): sửa theo review

Lý do: review chỉ ra (1) các phép kiểm của chính cổng không có test nào bắt khi bị xóa; (2) lời nhắc AC2 không in ra log CI; (3) fixture dùng ngày 2026-11-22 và 2026-12-13 sẽ đỏ theo lịch; (4) probe của cổng sập khi lỗi tiếng Việt trên Windows; (5) `order_path` ném `TypeError`, `AttributeError`, `OverflowError` thô với đầu vào sai kiểu. Đợt 1 ở trên giữ nguyên.

Lệnh:

```text
PYTHONUTF8=1 uv run pytest -q tests/domain/test_fr22_order_path.py tests/tools/test_fr22_tat_dinh.py
```

## Hành vi thêm

`tests/domain/test_fr22_order_path.py` (thêm 24 ca, tổng 54):

15. Sai kiểu thành `PathOrderError`: `stage` là `bool`, `rate` là `bool` hoặc `str` hoặc `10**400`; `skill_id` là `None`, `1`, `[]`; `gaps`, `edges`, `skills` là `str`, `None` hoặc phần tử sai kiểu; đầu cạnh không phải `str`; yêu cầu là `None` hoặc `str`; phần tử của lô không phải `PathRequest`.
16. `rate` = -0.0 hợp lệ và hòa với 0.0 (mã quyết định); cạnh lặp không đổi kết quả.

`tests/tools/test_fr22_tat_dinh.py` (thêm 10 ca, tổng 22):

17. Bốn bản giả đúng hình dạng, mỗi bản FAIL đúng vì một phép kiểm và test khẳng định câu hit cụ thể: A–Z (so thứ tự cứng), theo thứ tự đầu vào (xáo), lô trả một phần tử (lô), thứ tự theo `hash` (so hai hạt giống).
18. Bản giả ném `ValueError("Khoảng trống é à")` (bỏ `PYTHONUTF8` và `PYTHONIOENCODING`) FAIL với hit đọc được, cổng không sập.
19. Probe chạy đủ `FR22_SHUFFLES` (>= 20) biến thể xáo cộng một biến thể đảo ngược; cổng gọi probe với hai hạt giống khác nhau.
20. `main()` in lời nhắc "still deferred: ..." cho cổng PASS; không in chi tiết của cổng PASS khác; không ném `UnicodeEncodeError` trên ống cp1252.
21. Fixture dùng hạn 2099-12-31. Test `test_fr22_real_repo_passes_with_the_signals_deferral_in_the_detail` (đổi tên từ `..._and_prints_...`, vì nó chỉ kiểm chi tiết; việc in nằm ở ca 20) dùng repo thật và cố ý đỏ sau 2026-12-13.

## RED (đợt 2)

- `tests/domain/test_fr22_order_path.py` → 19 failed, 35 passed. Lý do: `request.skills` là `None`, `str` hoặc phần tử sai kiểu cho `AttributeError` hoặc `TypeError` thô (kể cả `unhashable type: 'list'` khi `skill_id` hoặc đầu cạnh là `list`); `10**400` cho `OverflowError` ở `math.isfinite`. 5 ca đã xanh: `stage` bool, `rate` bool, `rate` str, -0.0, cạnh lặp (đợt 1 đã có hàng rào).
- `tests/tools/test_fr22_tat_dinh.py` → 4 failed, 18 passed. Lý do: chi tiết PASS còn chứa "code not present yet" (ca repo thật); `main()` không in chi tiết khi PASS; `main()` ném `UnicodeEncodeError` trên ống cp1252; probe sập `AttributeError: 'NoneType' object has no attribute 'strip'` vì `UnicodeDecodeError` khi đọc stderr cp1252. Các ca bản giả (A–Z, thứ tự đầu vào, lô, hạt giống) và ca số lần xáo xanh ngay vì cổng đã có sẵn phép kiểm; giá trị của chúng được chứng minh bằng bảng đột biến bên dưới.

## GREEN (đợt 2)

Sửa `path_order.py` (`_items`, kiểm kiểu trước, kiểm miền `rate` trước `isfinite`), `check_gates.py` (`_deferral` tách khỏi `check_deferred`, chi tiết PASS mới, probe ép `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`, `errors="replace"`, chặn `None`; `main()` in chi tiết PASS có "still deferred" và `sys.stdout.reconfigure(errors="replace")`), ghi chú `deferred.json`.

- `uv run pytest -q tests/domain/test_fr22_order_path.py tests/tools/test_fr22_tat_dinh.py` → 76 passed (54 + 22).

## Kiểm đột biến cho chính cổng (đợt 2)

Sửa từng dòng của `tools/gates/check_gates.py`, chạy `tests/tools/test_fr22_tat_dinh.py`, khôi phục đúng byte (so MD5).

| Đột biến | Kết quả | Test đỏ |
|---|---|---|
| Bỏ phép so thứ tự cứng | 1 failed | `..._fails_on_a_well_formed_but_wrong_order` |
| Bỏ phép xáo đầu vào | 1 failed | `..._depends_on_input_order` |
| Bỏ phép so hai hạt giống | 1 failed | `..._depends_on_the_hash_seed` |
| Bỏ phép kiểm lô | 1 failed | `..._a_batch_gives_a_different_shape` |
| Chỉ một hạt giống | 2 failed | `..._depends_on_the_hash_seed`, `..._compares_two_different_hash_seeds` |
| `FR22_SHUFFLES = 0` | 1 failed | `..._runs_the_configured_number_of_shuffles` |
| Bỏ ép UTF-8 của probe | 1 failed | `..._vietnamese_crash_message_without_crashing` |
| `main()` không in lời nhắc khi PASS | 1 failed | `..._prints_the_signals_deferral_reminder_for_a_pass` |
| `main()` không `reconfigure` stdout | 1 failed | `..._survives_vietnamese_in_a_failing_detail_on_a_cp1252_pipe` |

Bản giả thứ tự theo `hash` khác nhau giữa `PYTHONHASHSEED` 0 và 1 trên đồ thị mẫu (test xanh và đột biến "một hạt giống" làm nó đỏ).

## Giả ngày (đợt 2)

Plugin pytest tạm thay `datetime.date.today()` của `check_gates`, chạy `tests/tools` và `tests/domain`:

| Hôm nay giả | Kết quả |
|---|---|
| 2026-11-23 | 2 failed (cả hai là test FR-24 của #138, hạn 2026-11-22, không thuộc đợt này), 446 passed. Không test FR-22 nào đỏ. |
| 2026-12-14 | 3 failed: hai test FR-24 như trên, và `test_fr22_real_repo_passes_with_the_signals_deferral_in_the_detail` (cố ý, hạn AC2). 445 passed. |

## Kiểm cuối (đợt 2)

- `uv run pytest -q` với DB `fx139_test` (đã xóa sau khi xong) → 1305 passed (1271 của đợt 1 cộng 34 ca mới).
- `uv run ruff check .` → sạch.
- `python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22` (cả `python` thuần, không đặt `PYTHONUTF8`) in:

```text
 [v] FR-22        Order path determinism                            PASS
        order check passed (expected order, 20 shuffles, PYTHONHASHSEED 0/1, batch); still deferred: match level, signals, insight sentences until 2026-12-13 (https://github.com/Dyuedu/HaiDoIT/issues/139)
```

## Đợt 2026-11-17 (#151, #106, #103): file dùng chung đổi, AC của issue này không đổi

Lý do: tỷ lệ kỹ năng thật (#151), phép 2 `select_cell` (#106) và ràng buộc lớp đọc (#103) sửa file mà issue này từng đụng:

  - `haido_core/domain/REGISTRY.md` (ghi thân hàm phép 2);
  - `haido_core/domain/registry.py` (`CellChoice.label` nới thành `str | None`, thêm `CellChoice.order` có mặc định);

Hành vi và AC của issue này không đổi: thay đổi chỉ thêm (phương thức `skill_rates` thật, trường `order` có mặc định, một biến môi trường ở prod, một đoạn tài liệu); `city_shares`, `newcomer_roles`, `learning_path`, `skill_roles` của `StatMarket` giữ nguyên. Chi tiết: `specs/151-ty-le-ky-nang-that/plan.md`.

- RED: không có, vì không có hành vi nào của issue này đổi; không test nào của issue này đổi kỳ vọng. RED của #151, #106, #103 nằm ở `specs/151-ty-le-ky-nang-that/tdd.md`, `specs/106-chon-o-quay-ve/tdd.md`, `specs/103-api-doc-ty-le-that/tdd.md`.
- GREEN (chạy thật, 2026-11-17): `uv run pytest -q` (Postgres thật, DB `fx151_test`, không skip) → 1580 passed; `cd web && npx vitest run` → 298 passed; `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` → 10 pass, 0 skip, 0 fail.

Cập nhật sau review (đợt 2, 2026-11-17): trong `StatMarket` chỉ `skill_rates` đổi thêm (404 khi ô không có hàng tỷ lệ, `n_scanned` nhất quán, chữ nhãn); hành vi và AC của issue này vẫn không đổi. RED và GREEN: `specs/151-ty-le-ky-nang-that/tdd.md` đợt 2.

## Đợt #217 (2026-11-25): lộ trình học thành chủ đề

Lý do: sửa file mà issue này từng đụng (trong số `fake_market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tools/gates/check_gates.py`, `web/lib/learning-path.ts`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/217-man-lo-trinh/tdd.md` đợt 4.

## Đợt #216 (2026-11-25): lộ trình thật trong StatMarket

Lý do: sửa file mà issue này từng đụng (trong số `stat_market.py`, `check_gates.py`, `envelope-meta.md`, `compose.prod.yml`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/216-lo-trinh-that/tdd.md`.

## Đợt sửa 2026-12-01 (#213, thứ tự lộ trình qua phép 8)

**Vì sao sửa**: #213 bỏ `order_key` và cho `build_stages`, validator `LearningPathData` và `advisor_service` gọi phép 8 `order_path`. Hành vi của issue này không đổi (thứ tự trong chặng vẫn theo FR-22, không AC nào đúng khác đi, hình response giữ nguyên). RED/GREEN: không có test cũ nào đỏ; test mới ở `specs/213-thu-tu-lo-trinh/tdd.md`.

## Đợt 2026-12-01 (#164)

Sửa code dùng chung theo #164 (kiểu làm việc: `job_posting_facts.work_model`, bốn số `remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` của `stat_cells`, migration 0011; `classify_version` và `config_version` của `rules.toml` cùng tăng như #283 FR-005). Hành vi của issue này không đổi, không AC nào đổi. Test "head duy nhất" và test cột của các file liên quan được cập nhật sang 0011 và cột mới. RED/GREEN của đợt này ở `specs/164-kieu-lam-viec/tdd.md`; toàn bộ test cũ của issue này vẫn xanh trong lần chạy toàn bộ cuối đợt.

## Đợt (2026-12-04): data lake của #362, #363

Lý do: `ci.yml`: job scraper cài thêm `duckdb`. Cổng tất định không đổi. Không đổi hành vi hay AC của issue này, nên không có RED mới.

- GREEN: `uv run pytest -q` → 1933 passed, 369 skipped.

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05): cổng FR-22 phủ mức khớp

Lý do: AC2 của #139 gồm mức khớp, tín hiệu và câu Insights. `build_match` (#230) đã có thân hàm nên cổng chạy nó: hai lần trên cùng đầu vào, và trên đầu vào có `posting_skills` và `have` xếp khác (đảo, lặp, 20 lần xáo), ở `PYTHONHASHSEED` 0 và 1. `deferred.json` mục `FR-22` chỉ còn tín hiệu và câu Insights, hạn 2026-12-13. AC2 chưa tick.

- RED (`tests/tools/test_fr22_tat_dinh.py`, chạy thật trước khi sửa cổng): 9 failed. Hai test cũ đòi chi tiết "still deferred: signals, insight sentences" (cổng còn in "match level, signals, insight sentences") và bảy test mới về `_fr22_match_probe` (chưa có), cổng FAIL khi mức khớp đổi theo thứ tự hoặc theo hạt giống, probe crash.
- GREEN: `tests/tools/test_fr22_tat_dinh.py` xanh; cổng thật PASS với "match level (build_match twice and reordered)". Toàn bộ: xem `specs/234-soi-tin-that/tdd.md`.


## Đợt #234 CI (2026-12-06)

Lý do: job cổng trên CI giờ cài phụ thuộc của dự án (`uv sync --locked`) và chạy cổng bằng `uv run`, vì phần mức khớp của FR-22 cần pydantic. Phần thứ tự học của issue này không đổi. RED và GREEN: `specs/234-soi-tin-that/tdd.md`, mục "Đợt CI (2026-12-06)".

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`check_gates`, `haido_api/learning_path.py`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.


## Đợt 2026-12-08: AC2 phần tín hiệu và câu nhận định (hạn 2026-12-13)

Lý do: làm nốt AC2 của #139 trước hạn, bỏ mục `FR-22` khỏi sổ hoãn để CI không còn in lời hoãn.

Lệnh:

```text
uv run --frozen pytest -q tests/api/test_gh139_tat_dinh_tin_hieu_insights.py tests/tools/test_fr22_tat_dinh.py tests/tools/test_ad11_ad21_rieng_tu.py
PYTHONHASHSEED=0 uv run --frozen pytest -q -m determinism tests/api/test_gh139_tat_dinh_tin_hieu_insights.py   (và PYTHONHASHSEED=1)
cd web && npx vitest run tests/gh139-tat-dinh-cau-nhan-dinh.test.ts
uv run --frozen python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24
```

### Hành vi

`tests/api/test_gh139_tat_dinh_tin_hieu_insights.py` (31 ca, cả file mang marker `determinism`, nên bước CI hai lượt `PYTHONHASHSEED` chạy nó):

22. Bảng `CASES` sáu mục (đọc giả backend, phí, DevOps; đọc qua cổng model với câu trả lời giả; `posting-check`; toàn cảnh): mỗi mục tính hai lần ra cùng kết quả và không rỗng.
23. Các mục đọc phủ đủ `fee_mentions`, `contacts`, `contact_quotes`, `company_named` (cả true và false), `title_level`; đọc bằng model giữ kênh, trích dẫn, phí.
24. `posting-check` với `skills` và `have` xáo (10 hạt giống) ra cùng `data`.
25. Toàn cảnh: `OverviewCounts` có mọi `Mapping` xáo thứ tự khóa (10 hạt giống) ra cùng `MarketOverviewData` (gồm `experience_open`, `city_lead`).
26. Hai tiến trình `PYTHONHASHSEED` 0 và 1 tính cả bảng ra cùng JSON.
27. Probe của cổng ổn định qua hai hạt giống.

`tests/tools/test_fr22_tat_dinh.py` (sửa 6 ca, thêm 8 ca): chi tiết PASS không còn "still deferred"; cổng có `path_order.py` không đọc sổ (mục quá hạn hay thiếu vẫn PASS); sổ thật không còn `FR-22`; `main()` vẫn in chi tiết PASS có lời hoãn (cổng giả) nhưng không in gì thêm cho FR-22; probe tín hiệu phủ đủ mục và có biến thể xáo; bản giả của probe FAIL đúng vì từng phép: khác trên cùng đầu vào, khác khi xáo, khác giữa hai hạt giống, thiếu mục, crash, thiếu file test web.

`tests/tools/test_ad11_ad21_rieng_tu.py`: sổ hoãn nay `{}` (trước là `{"FR-22"}`).

`web/tests/gh139-tat-dinh-cau-nhan-dinh.test.ts` (13 ca): toàn cảnh, vai trò cho người mới, kỹ năng theo vai trò (Python, Figma); mỗi view có câu để so; dựng hai lần cùng kết quả và không đổi envelope; xáo thứ tự khóa (10 hạt giống) không đổi câu lẫn view; toàn cảnh: xáo `places`, `years`, `level_mix` (và của từng vai trò) không đổi câu.

### RED (2026-12-08, chạy thật trước khi sửa cổng)

- `uv run --frozen pytest -q tests/api/test_gh139_tat_dinh_tin_hieu_insights.py` → 1 failed, 30 passed. Ca đỏ: `test_gh139_probe_cua_cong_on_dinh_qua_hai_hat_giong`, `AttributeError: module 'tools.gates.check_gates' has no attribute '_fr22_signals_probe'`. 30 ca xanh ngay: các phép (`FakePostingReader`, `ModelPostingReader`, `posting-check`, `build_market_overview`) vốn đã tất định; các ca này là kiểm đặc tính (characterization), giữ cho nó tất định về sau, không phải lỗi được sửa.
- `uv run --frozen pytest -q tests/tools/test_fr22_tat_dinh.py tests/tools/test_ad11_ad21_rieng_tu.py` → 15 failed, 56 passed. Lý do: chi tiết còn "still deferred" và hạn trong sổ (3 ca); cổng còn đọc sổ nên mục quá hạn hay thiếu làm FAIL (2 ca); sổ còn mục `FR-22` (2 ca: `test_fr22_real_repo_ledger_no_longer_defers_fr22`, `test_ad11_ad21_deferred_ledger_khong_con_muc_tam_cua_ad11`); `main()` còn in lời hoãn (1 ca); chưa có `_fr22_signals_probe`, `FR22_SIGNAL_CASES`, `FR22_WEB_TEST` (7 ca).
- Web: `npx vitest run tests/gh139-tat-dinh-cau-nhan-dinh.test.ts` → 13 passed ngay lần đầu (kiểm đặc tính, như trên). Phần đỏ của web nằm ở cổng: ca `test_fr22_gate_fails_without_the_web_insight_sentence_test` đòi cổng FAIL khi file vắng.

### GREEN

Thêm probe tín hiệu và câu nhận định vào `gate_fr22_tat_dinh` (`FR22_SIGNAL_CASES`, `FR22_SIGNALS_PROBE`, `_fr22_signals_probe`, `_fr22_signals_hits`; probe bỏ `HAIDO_MARKET_SOURCE*` và `HAIDO_POSTING_READER` khỏi môi trường để luôn đo nguồn giả), bỏ đọc sổ khi có `path_order.py`, đổi tên cổng, sổ hoãn thành `{}`.

- Ba file pytest trên → 102 passed.
- `-m determinism` với `PYTHONHASHSEED=0` → 31 passed; với `PYTHONHASHSEED=1` → 31 passed.
- vitest file mới → 13 passed; `npx eslint` file mới sạch; `npx tsc --noEmit -p .` không lỗi nào ở file mới (lỗi còn lại thuộc `tests/fr31-gh126-warning-checklist.test.tsx` của #126 đang làm song song); `web/tsconfig.tsbuildinfo` đã trả về.
- `check_gates.py --require ... FR-22 FR-24` → `[v] FR-22 Determinism: order, match, signals, insights PASS`, 10 pass, 0 skip, 0 fail; không còn dòng lời hoãn.
- `ruff check` sạch cho file test mới (`tools/` và `tests/tools/` nằm trong `extend-exclude`). Lỗi ruff còn lại của `ruff check .` thuộc file của agent khác đang làm song song (`posting_match.py`, `percentiles.py`, `test_ad17_web_fixtures.py`, `test_fr30_gh125_so_sanh_thi_truong.py`).

### Kiểm đột biến cho probe (2026-12-08)

Thay chuỗi probe trong bộ nhớ (không sửa file), gọi `_fr22_signals_hits()`:

| Đột biến | Kết quả |
|---|---|
| `market_overview` thêm danh sách lấy từ một `set` chuỗi (thứ tự theo hạt giống băm) | FAIL, 3 hit (xáo 0 và 1, và "differs between PYTHONHASHSEED=0 and PYTHONHASHSEED=1") |
| `posting_check` trả kèm thứ tự `skills` của query | FAIL, 2 hit "5 of 5 reordered inputs" |
| Đọc bằng model trả kèm thứ tự khóa của câu trả lời | FAIL, 2 hit "5 of 5 reordered inputs" |

### Ghi chú (không sửa, không thuộc file của đợt này)

- `web/lib/newcomer-roles-view.ts` `newcomerTakeaways`: biến `byTotalDesc` không sắp xếp gì (chỉ lọc `shareShown`), nên "nhóm đầu theo tổng tin" thật ra là ba vai trò đầu theo thứ tự máy chủ gửi (theo tỷ lệ entry). Vẫn tất định; chỉ là câu "dù tổng tin không nằm trong nhóm đầu" có thể sai nghĩa. Thuộc #338.
- `web/lib/skill-roles-view.ts` `skillInsight` tự so ngưỡng `0.2` và `0.6` trên web, trái AD-22 (máy chủ nên gửi cờ như `experience_open`). Tất định, nhưng nên chuyển lên máy chủ. Thuộc #338.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_core/domain/REGISTRY.md` (thêm một câu: phép 5 có thân hàm ở `percentiles.py`), `haido_api/posting_match.py` (thêm `build_market`; `build_match` không đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`haido_api/posting_match.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
