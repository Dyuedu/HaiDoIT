# Feature Specification: Bronze giữ được file raw bị ghi lại

**Feature Branch**: `fix/384-bronze-file-ghi-lai`

**Created**: 2026-12-08

**Status**: Implemented, chờ merge và deploy. Đếm 7 đêm sạch cho #364 từ ngày deploy. Sửa 2026-12-10 bởi #391: cùng logic hash ghi lên GCS; đếm đêm sạch tính từ lượt Airflow đầu tiên (09/12) thay vì silo.

**Input**: GitHub issue [#384](https://github.com/Dyuedu/HaiDoIT/issues/384) — Bronze must store rewritten raw files, not only appended lines. Sửa `scraper/bronze.py` của [#363](https://github.com/Dyuedu/HaiDoIT/issues/363).

## Bối cảnh

#363 coi số dòng đã có trên lake là watermark, dựa trên giả định crawler chỉ ghi nối thêm. Thực tế (đọc log và volume `deploy_scraper_data` trên VPS ngày 2026-12-08):

- Zalo và VietnamWorks ghi lại cả file mỗi đêm ("saved 119 jobs to data/raw/zalo.jsonl", file có đúng 118–119 dòng). TopCV dựng lại file từ SQLite (`open("w")`). Các nguồn còn lại ghi nối thêm.
- VietnamWorks: file 568/550/0/545 dòng, ít hơn 586 dòng đã lên lake ngày 04/12, nên 05–08/12 đều báo `truncated`, không ghi gì, `daily.sh` in `BRONZE HONG`.
- Zalo: 05–07/12 file vẫn 119 dòng, bằng watermark, nên báo `up_to_date` và mất cả ba ngày mà không có lỗi nào. 08/12 còn 118 dòng thì báo `truncated`.
- TopCV dựng lại file có thể đổi thứ tự dòng, nên `lines[watermark:]` có thể là dòng cũ, còn dòng mới bị bỏ sót.

## Thiết kế

- Dòng mới là dòng mà SHA-256 của nội dung chưa có trong các `payload` đã lưu của nguồn đó, bất kể vị trí trong file. Dòng trùng trong cùng file chỉ ghi một lần.
- Hash tính lại từ cột `payload` mỗi lượt: part do bản #363 ghi vẫn được tính, không cần thêm cột hay backfill lake.
- `line_no` từ nay là vị trí dòng trong file redacted của lượt ghi đó, không còn là khóa liên tục toàn nguồn.
- Bỏ trạng thái `truncated`. Lệnh chỉ thoát 1 khi lake chưa cấu hình.
- Log mỗi nguồn: số dòng ghi và số dòng đã có (`already N`).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mỗi đêm giữ được dòng mới dù crawler ghi lại file (Priority: P1)

**Independent Test**: `scraper/tests/test_bronze.py` trên `LocalFileSystem`.

**Acceptance Scenarios**:

1. **Given** lake đã có 5 dòng của nguồn, **When** file bị ghi lại còn 3 dòng gồm 1 dòng cũ và 2 dòng mới, **Then** ghi đúng 2 dòng mới, `skipped` là 1, `line_no` là vị trí trong file mới. (AC 1, AC 2)
2. **Given** file giữ nguyên số dòng nhưng toàn tin khác, **When** chạy bronze, **Then** ghi cả 3 dòng. (AC 1)
3. **Given** file dựng lại đổi thứ tự và thêm 1 dòng, **When** chạy bronze, **Then** chỉ ghi dòng chưa có. (AC 1)
4. **Given** file có hai dòng giống hệt, **When** chạy bronze, **Then** ghi một lần. (AC 1)
5. **Given** bronze đã chạy, **When** chạy lại trên cùng file, **Then** không ghi gì, `up_to_date`. (AC 3)
6. **Given** part ghi bằng bản #363, **When** chạy bản mới, **Then** các dòng trong part đó được tính là đã có. (AC 4)
7. **Given** file ghi lại ngắn hơn lake, **When** chạy `main`, **Then** thoát 0 và log có `written` cùng `already N`. (AC 2, AC 5)

### Edge Cases

- Dòng giống hệt dòng của một ngày trước (tin không đổi nội dung) không ghi lại. Việc tin còn xuất hiện trong ngày nằm ở `listings` (`job_urls` của seen file), đó là dữ kiện #364 dùng để dựng quan sát.
- Mỗi lượt đọc cột `payload` của mọi part của nguồn. Lake hiện khoảng 15 MB; khi lớn tới mức chậm thì lưu hash riêng.
- Các ngày đã mất (Zalo 05–07/12, VietnamWorks 05–08/12) không khôi phục được vì file raw đã bị ghi lại.
