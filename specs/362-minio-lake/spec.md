# Feature Specification: MinIO chạy riêng trên VPS làm data lake

**Feature Branch**: `feat/362-363-minio-bronze`

**Created**: 2026-12-04

**Status**: Retired 2026-12-10 bởi #391 (quyết định của chủ dự án): data lake chuyển sang GCS. Service `lake`/`lake-init`, `deploy/lake-init.sh`, `lake-policy.json`, `lake.env.example`, `HAIDO_LAKE_*` trong `.env.example` và `tests/deploy/test_gh362_lake.py` đã gỡ; deploy dừng container lake. Volume `deploy_lake_data` giữ tới khi bronze trong silo được chép sang GCS (T010 của #391). Các AC của issue này không còn áp dụng. Đợt 2026-12-10 (#400): hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#362](https://github.com/Dyuedu/HaiDoIT/issues/362) — Run MinIO privately on the VPS as the data lake. Một phần của [DEC-13 #361](https://github.com/Dyuedu/HaiDoIT/issues/361). Phục vụ #363.

## Bối cảnh

Người dùng chọn MinIO ngày 04/12/2026. Bản Community của MinIO đã archive. Ngày 04/12/2026, `docker pull minio/minio` báo repo không tồn tại, còn `quay.io/minio/minio` trả 401, nên không ghim được image chính thức. Dùng `pgsty/silo`: bản fork MinIO còn được bảo trì (AGPL-3.0, release 2026-11-12), giữ nguyên API S3, biến `MINIO_*` và định dạng dữ liệu. Code chỉ gọi API S3, nên đổi sang SeaweedFS hay AWS S3 chỉ cần đổi endpoint.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Pipeline có một kho object riêng tư (Priority: P1)

**Why this priority**: Mọi AC của #362; #363 cần nó.

**Independent Test**: `tests/deploy/test_gh362_lake.py`; chạy thật bằng Docker trên máy local (ghi trong `tdd.md`).

**Acceptance Scenarios**:

1. **Given** `compose.scraper.yml`, **When** đọc service `lake`, **Then** image ghim cả tag lẫn digest, không phải `latest`. (AC 1)
2. **Given** service `lake` và `lake-init`, **When** đọc, **Then** không có `ports:`; chỉ container cùng mạng compose mới gọi được. (AC 2)
3. **Given** volume trống, **When** `up -d lake` rồi `run --rm lake-init`, **Then** có bucket `haido-lake`, user pipeline và policy của nó; chạy `lake-init` lần hai không lỗi và không đổi gì. (AC 3)
4. **Given** key của pipeline, **When** đọc, ghi, liệt kê trong `haido-lake`, **Then** được; **When** xóa object hay đụng bucket khác, **Then** bị từ chối. (AC 4)
5. **Given** `scraper`, `scraper-browser`, `warehouse`, **When** đọc env của chúng, **Then** không có `lake.env`, nơi chứa key root; chỉ `lake` và `lake-init` đọc file này. (AC 4)
6. **Given** dữ liệu đã ghi, **When** khởi động lại container `lake`, **Then** dữ liệu còn, vì nằm trên volume có tên. (AC 5)
7. **Given** VPS, **When** bật `lake`, **Then** ghi RAM và đĩa trước và sau. (AC 6, đo trên VPS khi deploy, ghi vào `tdd.md`)

### Edge Cases

- VPS chưa có `lake.env`: `vps-deploy.sh` in một dòng rồi bỏ qua bước lake. Deploy API và web không hỏng.
- Không bật console web (`MINIO_BROWSER=off`): không có cổng nào mở để đăng nhập.
- Policy không có `s3:DeleteObject`: bronze bất biến được giữ cả ở tầng quyền, không chỉ trong code.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.
