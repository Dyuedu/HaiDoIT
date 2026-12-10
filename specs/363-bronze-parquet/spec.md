# Feature Specification: Bronze Parquet theo ngày trong data lake

**Feature Branch**: `feat/362-363-minio-bronze`

**Created**: 2026-12-04

**Status**: Implemented và chạy trên VPS từ 04/12. Sửa 2026-12-08 bởi #384: chọn dòng mới theo hash nội dung thay vì watermark đếm dòng. Sửa 2026-12-10 bởi #391: bronze không còn chạy trong `daily.sh`; Airflow chạy `bronze.py` với `HAIDO_LAKE_ENDPOINT=gs://haido-data-bronze` sau lượt đêm, cùng layout `bronze/{postings,listings}/source=/snapshot_id=/part-k.parquet`. Đợt 2026-12-10 (#400): hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#363](https://github.com/Dyuedu/HaiDoIT/issues/363) — Write each source's redacted postings to the lake as daily bronze Parquet. Một phần của [DEC-13 #361](https://github.com/Dyuedu/HaiDoIT/issues/361). Cần #362. Phục vụ #364 (replay).

## Bối cảnh

Crawler ghi nối thêm vào `data/raw/<nguồn>.jsonl` (`write_jsonl` mở file ở chế độ `"a"`). Sửa 2026-12-08 (#384): giả định này sai với Zalo, VietnamWorks (ghi lại cả file) và TopCV (dựng lại từ SQLite). File không chia theo ngày, và dòng không có thời điểm lấy về. `redact.py` mỗi lượt ghi lại toàn bộ `data/redacted/<nguồn>.jsonl` từ raw, giữ nguyên thứ tự dòng. Danh sách tin thấy trong ngày nằm ở `data/seen/<snapshot>/<nguồn>.json`, và `job_observations` được dựng từ file này. Muốn replay một ngày (#364) thì cần cả hai thứ.

## Thiết kế

- `bronze/postings/source=<nguồn>/snapshot_id=<YYYY-MM-DD>/part-<k>.parquet`. Cột: `line_no` (vị trí dòng trong file redacted, đếm từ 0), `job_url`, `ingested_at` (UTC, lúc ghi lên lake), `payload` (nguyên dòng JSON đã redact).
- `bronze/listings/source=<nguồn>/snapshot_id=<YYYY-MM-DD>/part-<k>.parquet`. Một dòng mỗi part: `listing_complete`, `unresolved`, `error`, `job_urls` (list), `ingested_at`.
- `source` và `snapshot_id` nằm trong đường dẫn kiểu hive, không lặp trong file. DuckDB và pyarrow đọc chúng ra thành cột.
- ~~**Watermark** là tổng số dòng các part postings của nguồn.~~ Từ #384: dòng mới là dòng có SHA-256 nội dung chưa có trong `payload` đã lưu của nguồn, bất kể vị trí. Không có file trạng thái riêng: lake là nguồn sự thật.
- Ghi xong không sửa: mỗi lần có dữ liệu mới là một `part-<k>` mới; không ghi đè, không xóa. Key của pipeline cũng không có quyền xóa (#362).

Khác thân issue: issue ghi `bronze/<source>/snapshot=...` với cột `source`, `snapshot_id`. Bản này tách `postings` và `listings`, và đưa `source`, `snapshot_id` vào đường dẫn. Thân issue đã sửa cho khớp.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mỗi đêm giữ lại raw của ngày đó (Priority: P1)

**Why this priority**: Mọi AC của #363.

**Independent Test**: `scraper/tests/test_bronze.py` (filesystem local thay cho S3); chạy thật với MinIO của #362 trong Docker local.

**Acceptance Scenarios**:

1. **Given** file redacted của một nguồn có 5 dòng và lake trống, **When** chạy bronze cho snapshot S, **Then** có đúng một file `postings/source=<nguồn>/snapshot_id=S/part-0.parquet` với 5 dòng, `line_no` 0–4, `payload` đúng từng dòng. (AC 1)
2. **Given** nguồn đó có thêm 2 dòng, **When** chạy bronze cho snapshot S+1, **Then** file mới chỉ có 2 dòng, `line_no` 5–6. (AC 1)
3. **Given** bronze đã chạy cho S, **When** chạy lại mà không có dòng mới, **Then** không ghi file nào và báo `up_to_date`. (AC 2)
4. **Given** có thêm dòng trong cùng ngày S (chạy tay lần hai), **When** chạy bronze, **Then** ghi `part-1`, không ghi đè `part-0`. (AC 2)
5. **Given** file redacted bị ghi lại, kể cả ngắn hơn những gì lake đang giữ, **When** chạy bronze, **Then** ghi các dòng có nội dung chưa có, báo số dòng đã có, các nguồn khác vẫn chạy, lệnh thoát 0. (Đổi 2026-12-08 bởi #384; trước đó báo `truncated` và thoát 1, làm mất dữ liệu Zalo và VietnamWorks.)
6. **Given** seen file của S, **When** chạy bronze, **Then** có `listings/.../snapshot_id=S/part-0.parquet` đúng `listing_complete`, `unresolved`, `error`, `job_urls`; chạy lại mà seen không đổi thì không ghi thêm, seen đổi thì ghi `part-1`.
7. **Given** chỉ có `data/raw` mà không có `data/redacted`, **When** chạy bronze, **Then** không đọc `data/raw`; lake không nhận gì chưa qua redact. (AC 1, AD-21)
8. **Given** bronze hỏng (lake tắt hoặc thiếu cấu hình), **When** chạy `daily.sh`, **Then** `job_observations` vẫn có dòng của ngày và `BEAT_ONE` không đổi; log ghi rõ bronze hỏng. (AC 3)
9. **Given** lake có dữ liệu, **When** DuckDB `read_parquet(..., hive_partitioning=true)` đếm theo `source`, `snapshot_id`, **Then** ra đúng số dòng. (AC 4)
10. **Given** `HAIDO_LAKE_ENDPOINT`, **When** tạo filesystem, **Then** dùng `pyarrow.fs.S3FileSystem` với endpoint đó, path-style, scheme theo URL; code không gọi API riêng của MinIO. (AC 5)

### Edge Cases

- Lượt đầu tiên: mọi dòng redacted đang có (từ trước khi có bronze) vào partition của ngày chạy đầu tiên. `data-model.md` ghi điều này. Dòng cũ không có ngày lấy về, nên không chia lại được.
- Nguồn không có file redacted thì bỏ qua postings; nguồn không có seen file thì bỏ qua listings.
- Log chỉ in số dòng và tên file, không in giá trị.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.
