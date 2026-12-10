# TDD: Lương đăng tuyển theo cấp (#191)

## Lệnh test

```bash
export HAIDO_TEST_DATABASE_URL=postgresql+psycopg://<user>:<mật khẩu>@127.0.0.1:5433/haido_test   # cổng 5433, DB haido_test
uv run pytest -q tests/domain/test_gh191_salary_parser.py tests/domain/test_gh191_posting_distributions_salary.py \
  tests/core/test_ad10_rules_config.py tests/db tests/steps/test_gh191_salary_ingest.py \
  tests/steps/test_gh191_aggregate_salary_step.py tests/steps/test_gh191_market_salary_end_to_end.py \
  tests/api/test_gh191_level_pay_builder.py tests/api/test_gh191_level_pay.py
```

Chạy riêng từng nhóm, không chạy hai pytest cùng lúc vì dùng chung `haido_test`: `tests/api`; `tests/steps tests/db tests/tools tests/domain`; phần còn lại (`--ignore` bốn thư mục trên). Sinh lại `docs/api/openapi.json`: `HAIDO_UPDATE_OPENAPI=1 uv run pytest -q tests/api/test_ad17_routes.py`.

## Danh sách hành vi

1. Bộ giải: mọi định dạng thật trên prod (khoảng, "Từ", "A-", "Tới" x 0,9, theo năm chia 12, USD không giá trị, "tr" thắng "$", ẩn/thỏa thuận/rỗng không giá trị), cận của config, hệ số và cận đọc từ config, tất định (`test_ad10_gh191_*`, `test_ad5_gh191_*`).
2. Config `[salary]` (AD-10): giá trị thật, đọc từ file, 13 ca sai là `ConfigError` tiếng Việt, ngưỡng 30 là `min_sample`; `config_version` 2026-12-09.1.
3. Migration 0019: head duy nhất, hai cột nullable, không cột chữ lương, hạ cấp bỏ hai cột (`test_ad4_gh191_*`, `test_ad11_gh191_*`).
4. `ingest` lưu giá trị và phiên bản; chạy lại không thêm; đổi chữ lương ở nguồn thì thêm phiên bản; kho không có chữ lương (AD-11).
5. Đường làm mới: tin cũ (`salary_version` NULL) còn trong cửa sổ có giá trị sau MỘT lượt ingest, cả tin không quan sát hôm đó; đổi `parser_version` giải lại; tin mất khỏi `jobs` giữ nguyên.
6. Phân bố lương của ô: trung vị dưới của thành viên trong ô, cụm không lương bị bỏ, tổng là số cụm ghi lương, entry gộp cấp, ngoài cửa sổ không góp, tất định; ở `aggregate` thật qua `ingest`, cụm nhiều nguồn.
7. `market.salary` (#125) là `compared` và D3 (#126) có số khi ô đủ 30 cụm ghi lương; 29 thì không.
8. API `levels[].pay`: ok ở 30, chưa đủ ở 29, `n_stated` ở cả hai trạng thái, không số thay thế, ba mốc bằng cách tính của #125 và làm tròn nửa lên, mọi cấp đều có `pay`, `meta.cells[cấp].n_by_measure.salary`, Envelope bắt lệch, không xếp theo lương, hình khóa đúng (`test_ad17_gh191_*`, `test_ad5_gh191_*`).
9. AD-7: `_ladder_salary` chỉ đọc `stat_posting_distributions`, SQL thật không chạm bảng tin, không `SUM/AVG/GROUP BY/percentile_cont`.
10. Bản giả bằng bản thật khi gieo cùng số (`data` và `n_by_measure`).
11. Fixture web sinh từ API giả và so bằng nhau (`tests/api/test_ad17_web_fixtures.py`).

## RED (2026-12-09)

Test viết trước code, chạy khi chưa có code nào của #191 (chỉ có test và `sed` đổi head sang 0019).

**Nhóm Python (config, db, domain, steps; có Postgres)**: `uv run pytest -q` trên `tests/domain/test_gh191_salary_parser.py`, `tests/domain/test_gh191_posting_distributions_salary.py`, `tests/core/test_ad10_rules_config.py`, `tests/db`, `tests/steps/test_gh191_*`, `test_gh125_posting_distributions_step.py`, `tests/domain/test_gh125_posting_distributions.py`: **96 failed, 240 passed**.

- `test_gh191_salary_parser.py` 50 failed: `ModuleNotFoundError: haido_core.domain.salary` (nhập trễ trong hàm nên mỗi ca đỏ riêng).
- `test_gh191_posting_distributions_salary.py` 8 failed (`CountedPosting` chưa có `salaries`).
- `test_ad10_rules_config.py` 16 failed (chưa có `[salary]`, `RulesConfig.salary`; `config_version` còn 2026-12-07.1).
- `tests/db` 12 failed: 10 test head đã đổi sang `0019_haido_fact_salary` (head vẫn là 0018) và 2 test của `test_gh191_salary_columns.py` (chưa có hai cột). Hai test còn lại của file (không cột chữ lương, hạ cấp) đã xanh ngay vì chưa có gì để sai.
- `tests/steps/test_gh191_salary_ingest.py` 5 failed, 2 passed (2 test "chạy lại không thêm phiên bản" và "không có chữ lương trong kho" xanh ngay ở RED vì chưa lưu gì: chúng bảo vệ hồi quy, không phải bằng chứng cho hành vi mới); `test_gh191_aggregate_salary_step.py` 4 failed; `test_gh191_market_salary_end_to_end.py` 2 failed (cột chưa có).

**Nhóm API**: `tests/api/test_gh191_level_pay_builder.py`, `test_gh191_level_pay.py`, `test_gh118_level_ladder_builder.py`, `test_gh118_level_ladder.py`, `test_gh118_level_ladder_stat.py`, `test_ad17_ordinal_allowlist.py`, `tests/tools/test_gh118_ad7.py`: **37 failed, 51 passed**: `build_level_ladder` chưa nhận `salary` và `LadderLevel` chưa có `pay` (16 + 12 test mới), `n_by_measure` của ô cấp chưa có `salary`, `Ordinal` allowlist nêu `LadderPay.n_stated` chưa có trong schema, `_ladder_salary` chưa có ở `stat_market.py`.

Các test sửa sau RED, chưa có lượt đỏ riêng: `test_ad17_routes.py::test_ad17_display_chi_do_suppression_for_quyet` (phân vị lương theo cấp đọc mẫu số `salary`) và `tests/api/test_ad17_web_fixtures.py` (fixture phải sinh lại).

## Đỏ lúc dựng (không phải RED của hành vi)

- Bảng `job_posting_facts` chỉ-thêm (trigger chặn UPDATE): ba test mô phỏng "hàng cũ chưa giải" phải tắt trigger lúc dựng dữ liệu, như `test_gh283_ingest_classify.py` đã làm.
- `test_ad4_snapshot_schema.py` có danh sách cột cố định: thêm hai cột.
- Bản đầu của test so bản giả với bản thật của #118 không gieo lương nên lệch `pay`: gieo thêm `stat_posting_distributions`.

## GREEN (2026-12-09)

Sau khi có code (`salary.py`, `[salary]`, migration 0019, ingest, aggregate, `pay`), sinh lại `openapi.json` và fixture web:

- `tests/api`: **1784 passed**.
- `tests/steps tests/db tests/tools tests/domain`: **1286 passed**.
- Phần còn lại (`tests` bỏ bốn thư mục trên): **529 passed**.
- `uv run ruff check haido_api haido_core tests`: All checks passed (sau `--fix` sắp import ở hai test mới).
- `uv run python tools/gates/check_gates.py`: 10 gates, 10 pass.
- `alembic heads`: `0019_haido_fact_salary` (head duy nhất).
- Chạy lại sau `ruff --fix` các test #191 và `test_gh180_spec_records.py` (đã có mọi ghi chú đợt): 95 passed.

Đường làm mới tin cũ: `test_ad4_gh191_duong_lam_moi_tin_cu_trong_cua_so_co_gia_tri_sau_mot_lan_ingest` xanh: sau MỘT lượt `ingest`, tin còn trong cửa sổ mà không quan sát hôm đó có giá trị; không cần backfill riêng khi deploy (snapshot đã `published` trước đó giữ nguyên 0/30).

## Web

Đợt web (2026-12-09), `web/`. Lệnh: `cd web && npx vitest run tests/gh191-level-ladder-pay.test.tsx` rồi cả bộ `npx vitest run`.

Hành vi: (1) cấp `ok` in "Lương đăng tuyển: <P25>–<P75> triệu, trung vị <P50> triệu (<n_stated>/<count> tin ghi lương)"; (2) cấp chưa đủ in "Lương: chưa đủ dữ liệu (<n>/30 tin ghi lương)", 30 là `meta.thresholds.min_sample`, không có số tiền; (3) số in là số của API, đổi trong reply thì chữ đổi (AD-22); (4) bảng có cột "Lương đăng tuyển" và một ghi chú sau bảng; (5) AC5 của #118 vẫn qua khi có chữ lương, không từ cấm nào được miễn; (6) envelope có `pay` sai hợp đồng (thiếu, status lệch ngưỡng, `n_stated` lệch meta hay lớn hơn `count`, p25 > p50 > p75 sai thứ tự, mốc không phải percentile hay khác ô, chưa đủ mà vẫn có số) thì `unreadable`.

RED: `tests/gh191-level-ladder-pay.test.tsx` (20 test): **18 fail, 2 pass**. Lý do: `payText`, `payNote` chưa có trong view, bảng chưa có cột lương, `isLevelLadderEnvelope` chưa kiểm `pay` nên mọi envelope hỏng vẫn được nhận. Hai test pass là các phép thử không phụ thuộc mã mới (ví dụ envelope thật vẫn đọc được).

GREEN: sau khi thêm kiểu `LadderPay`, `isPay` ở `lib/level-ladder.ts`, `payText`/`payNote` ở `lib/level-ladder-view.ts`, cột và ghi chú ở `level-ladder-screen.tsx`: `npx vitest run` **843 passed (66 file)**; `npx tsc --noEmit`, `npm run lint`, `npm run build` sạch. Hai test cũ của #118 (`gh118-level-ladder-screen.test.tsx`) sửa vì bảng nay có ba cột (tiêu đề cột và `getAllByRole("cell")[0]`); không đổi hành vi nào của #118.

Quyết định: chữ lương tránh "tháng" nên không cần miễn trừ AC5; ghi chú dưới bảng không nhắc "mỗi tháng". Web chỉ đổi đơn vị VND sang triệu để in (chia 10^6, tối đa hai chữ số thập phân), không tính số mới. Khác màn Soi tin (#125 in đồng, "đ/tháng"): màn bậc thang in triệu theo yêu cầu của #191 và vì AC5 cấm "tháng"; hai màn cùng số từ API.

## Đợt sửa theo review (2026-12-09)

Lý do: các phát hiện của review (ghi chú lương thiếu đơn vị và USD, "20–20 triệu", cận dưới 0 của khoảng lương, snapshot chưa có phân bố in "0/30" sai sự thật, `FactLabeler` đọc `rules.toml` ngầm, docstring sai).

Lệnh: `cd web && npx vitest run tests/gh191-level-ladder-pay.test.tsx`; `HAIDO_TEST_DATABASE_URL=... uv run pytest tests/domain/test_gh191_salary_parser.py tests/api/test_gh191_level_pay.py tests/steps/test_gh191_salary_ingest.py -q`.

Hành vi mới: (1) ghi chú dưới bảng nói "VND mỗi tháng" và "Chưa gồm tin ghi lương bằng USD", phần tử `data-pay-note` miễn kiểm từ cấm AC5 (như `data-skill-name`), kiểm AC5 giữ nguyên với mọi chữ khác; (2) P25 bằng P75 (hoặc cùng làm tròn) in một giá trị; (3) cận dưới đúng 0 là "Tới B", "0.1 - 3 triệu" vẫn là trung điểm, `parser_version` ghim `salary-1`; (4) snapshot chưa có hàng phân bố nào thì `level-ladder` 404 `unknown_cell`; (5) `FactLabeler` và `plan_ingest` bắt buộc nhận `salary`.

### RED

- Web `gh191-level-ladder-pay.test.tsx`: **4 failed, 18 passed** (ghi chú chưa có đơn vị và USD: 3 test dùng `NOTE` và 1 test ghi chú đơn vị; hai ca "một giá trị" nằm trong cùng nhóm đỏ do chữ còn "a–a").
- `test_gh191_salary_parser.py`: **3 failed** (ba ca cận dưới 0 ra trung điểm thay vì "Tới B"); test ghim `salary-1` đỏ lúc đầu chỉ vì viết sai tên thuộc tính (`SalaryConfig.version`), sửa rồi xanh, không tính là RED của hành vi.
- `test_gh191_level_pay.py`: **1 failed** (snapshot không có hàng phân bố trả 200 với "0/30" thay vì 404).
- `test_gh191_salary_ingest.py`: **1 failed** (`FactLabeler(cfg)` và `plan_ingest(...)` không truyền `salary` chưa ném `TypeError`).

### GREEN

- Sửa `level-ladder-view.ts`, `level-ladder-screen.tsx`, `salary.py`, `stat_market.py` (404), `ingest.py` (`salary` bắt buộc), `tools/classify_eval/evaluate.py`; test cũ đổi theo: `gh118-level-ladder-view.test.ts` (miễn `payNote` khỏi kiểm từ cấm), `test_ad4_ingest.py` (truyền `salary=`), `test_gh118_level_ladder_stat.py` (ô mọi cấp kèm một hàng phân bố làm dấu "đã tính phân bố", `marked=False` cho snapshot trước 0018), `test_ad17_meta_nguon_stat.py` (hàng dấu chỉ trong lúc gọi `level-ladder`, vì `posting-check` đòi tổng phân bố khớp ô).
- Web: `npx vitest run` **845 passed (66 file)**; `npx tsc --noEmit`, `npm run lint`, `npm run build` sạch.
- `tests/api`: **1785 passed**.

## Đợt 2026-12-10: Soi tin theo DEC-10

Lý do: DEC-10 (#136) đã chốt; Soi tin (#125, #126) thiếu trung vị, ghi chú "lương đăng tuyển, không phải lương thực nhận", số tin ghi lương ở trạng thái đủ mẫu; tin dán "Tới X" so ở X trong khi mẫu thị trường góp 0,9X; trần lương của D3 cùng luật.

Lệnh: `uv run pytest tests/api/test_gh191_soi_tin_pay.py -q`; `cd web && npx vitest run tests/gh191-soi-tin-pay.test.tsx`; rồi ba phần pytest, vitest, tsc, lint, build, ruff.

Hành vi: (1) `market.salary.median` là P50 cùng hàm với P25, P75; (2) "Tới X" (và cận dưới 0) của tin dán so ở X x `upto_factor` đọc từ cấu hình, `converted` giữ X; (3) trần D3 cùng luật; (4) dòng lương in "trung vị" và "n tin ghi lương" khi đủ mẫu, "chưa đủ dữ liệu (X/30 tin ghi lương)" khi chưa đủ; (5) ghi chú lương `data-pay-note` luôn có khi `ready`; (6) không có trung bình; (7) bộ kiểm web từ chối `median` sai.

### RED

- `tests/api/test_gh191_soi_tin_pay.py`: **8 failed, 2 passed** (không có `median`, "Tới X" so nguyên X, `upto_factor` chưa là tham số của `build_market` và `market_sign_inputs`; hai ca pass là ca "cận dưới 0" và "khoảng giữ nguyên", đúng cả trước khi sửa).
- `web/tests/gh191-soi-tin-pay.test.tsx`: **5 failed, 2 passed** (fixture chưa có `median`, chưa có `payNote`, bộ kiểm chưa đòi `median`).

### GREEN

- Sửa code như `plan.md`; sinh lại fixture web (AD-17) và `docs/api/openapi.json`; test cũ đổi theo vì hình có thêm `median` (`posting_examples.py`, `test_fr30_fr31_posting_ready_shapes.py`, `test_gh387_gh389_posting_summary.py`, `fr30-fr31-posting-ready.test.ts`) và chữ detail của lương (`gh125-market-comparison.test.tsx`).
- `tests/api`: **1795 passed**. Web `npx vitest run`: **852 passed (67 file)**; `npx tsc --noEmit`, `npm run lint`, `npm run build` sạch; `ruff check haido_api haido_core tests` sạch.
- `tests/steps tests/db tests/tools tests/domain` (có Postgres): **1293 passed**. Phần còn lại (`tests` trừ bốn thư mục trên và `tests/api`): **518 passed, 11 skipped** (chạy không có `HAIDO_TEST_DATABASE_URL`, nên 11 test postgres bị bỏ qua; chưa chạy lại với DB).

## Đợt 2026-12-10, vòng sửa review (người dùng quyết một giá trị so sánh)

Lý do: người dùng quyết 2026-12-10 rằng tin dán rút về MỘT giá trị theo luật mỗi tin của mẫu thị trường (`salary.py`): khoảng là trung điểm (trước đó so cả khoảng giao khoảng giữa), "Từ A" là A, "Tới X" và "0 - X" là X x `upto_factor`, Decimal nửa lên; vị trí là giá trị ấy so với P25 đến P75, biên tính trong. Review còn chỉ ra: API không đưa giá trị đã so; nhãn D3 "Lương trần của tin" gọi 36 triệu là trần của tin ghi 40 triệu; lương 0 ra `below`; ghi chú lương dùng chữ của thang cấp bậc; "0–X" và "0 tin ghi lương" in sai; `FakeMarket` gọi `load_rules()` rải rác; test "cận dưới 0" không phân biệt được hai cách đọc.

Lệnh: `uv run pytest tests/api/test_gh191_soi_tin_pay.py -q`; `cd web && npx vitest run tests/gh191-soi-tin-pay.test.tsx tests/gh125-market-comparison.test.tsx`; rồi ba phần pytest, vitest, tsc, lint, build, ruff.

Hành vi: (1) `posting_salary_value` (Decimal) thay `posting_salary_band`, dùng cho `_position`, `market.salary` và D3; (2) `market.salary.compared_vnd_month` (dương khi `compared`, `null` ở mọi trạng thái khác, schema và bộ kiểm web ép); (3) D3 bắn theo giá trị so, `salary_ceiling_vnd_month` vẫn là mức cao nhất tin ghi, thêm `compared_vnd_month` ở dữ kiện; web hiện "Lương cao nhất tin ghi" và "Mức lương dùng để so"; (4) lương 0 là `not_numeric` (D3: `no_numeric_salary`); (5) web in "so ở mức X đ/tháng" khi khác mức tin ghi, "đến X" cho cận dưới 0, bỏ mệnh đề khi thiếu n; (6) ghi chú lương riêng của Soi tin; (7) `FakeMarket` giữ `self._rules`.

### RED

- Python (năm tệp cũ sửa theo hợp đồng mới: `test_gh125_market_signs.py`, `test_fr31_gh126_posting_warnings.py`, `test_fr30_fr31_posting_ready_shapes.py`, `test_ad17_ordinal_allowlist.py`, `test_gh191_market_salary_end_to_end.py`): **99 failed, 42 passed** (thiếu `compared_vnd_month` ở schema và `salary_compared_vnd_month` ở `MarketSignInputs`, ví dụ `ready` thiếu trường nên mọi ca dựng từ nó đỏ). `tests/api/test_gh191_soi_tin_pay.py` viết lại (36 test): **không chạy được ở bước thu thập** (`ImportError: posting_salary_value`), tức đỏ toàn bộ.
- Web `gh191-soi-tin-pay.test.tsx` + `gh125-market-comparison.test.tsx` (chạy với ba file `web/lib` đã đảo về trạng thái trước vòng sửa, fixture mới): **8 failed, 13 passed** (ghi chú lương vẫn là chữ của thang cấp bậc, không có "so ở mức", "0–X" chưa thành "đến X", vẫn in "0 tin ghi lương" khi thiếu n, bộ kiểm chưa ép `compared_vnd_month`, nhãn D3 vẫn là "Lương trần của tin", detail của AC3 chưa có "so ở mức").

### GREEN

- Sửa code như `plan.md` (đợt 2026-12-10); sinh lại fixture web (AD-17, `posting-check-*.json`) và `docs/api/openapi.json`; cập nhật `docs/api/envelope-meta.md`; test cũ đổi theo hợp đồng (`posting_examples.py`, `test_fr30_fr31_posting_ready_shapes.py`, `test_gh387_gh389_posting_summary.py`, `test_ad17_ordinal_allowlist.py`, `test_gh125_market_signs.py`, `test_fr31_gh126_posting_warnings.py`, `test_gh191_market_salary_end_to_end.py`, `fr30-fr31-posting-ready.test.ts`, `gh125-market-comparison.test.tsx`). Ca "cận dưới 0" viết lại để phân biệt hai cách đọc (0 - 8,5 triệu là `below`, 0 - 23 triệu là `above`); thêm trung điểm 5 - 9 triệu là `below`, biên P25 và P75, 29 và 30 tin ghi lương, lương 0 là `not_numeric`, nhãn D3.
- `tests/api/test_gh191_soi_tin_pay.py`: **36 passed**. Web `npx vitest run`: **859 passed (67 file)**; `npx tsc --noEmit`, `npm run lint`, `npm run build` sạch; `ruff check haido_api haido_core tests` sạch.
- `tests/api`: **1821 passed**. `tests/steps tests/db tests/tools tests/domain` (có Postgres): **1293 passed**. Phần còn lại (`tests` trừ bốn thư mục trên và `tests/api`, có Postgres): **529 passed, 0 skipped**. `tests/api/test_ad17_web_fixtures.py` xanh (fixture khớp API giả).

## Đợt 2026-12-10 (#132)

File chung `web/lib/level-ladder-view.ts` và `web/app/components/level-ladder/level-ladder-screen.tsx` đổi câu dẫn (số tin sang ô số riêng, DEC-6); hành vi của issue này không đổi, test của issue này vẫn xanh (web 861 passed).
