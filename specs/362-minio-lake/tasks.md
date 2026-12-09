# Tasks: MinIO chạy riêng trên VPS

**Input**: `specs/362-minio-lake/`

**Tests**: Viết trước theo `tdd.md`.

## Phase 1: Test

- [x] T001 Test ghim image, không cổng, không `lake.env` ở service khác, volume có tên, trong `tests/deploy/test_gh362_lake.py`
- [x] T002 Test policy: chỉ `haido-lake`, không `DeleteObject`
- [x] T003 Test `vps-deploy.sh` bỏ qua lake khi thiếu `lake.env`; workflow chép file lake

## Phase 2: Implementation

- [x] T004 `deploy/compose.scraper.yml`, `deploy/lake-init.sh`, `deploy/lake-policy.json`, `deploy/lake.env.example`, `deploy/.env.example`
- [x] T005 `deploy/vps-deploy.sh`, `.github/workflows/deploy.yml`

## Phase 3: Kiểm thật

- [x] T006 Docker local: up, init hai lần, ghi và đọc bằng key pipeline, xóa bị từ chối, restart còn dữ liệu
- [ ] T007 VPS: đo RAM, đĩa trước và sau (khi deploy)

## Cập nhật 2026-12-10 (#391)

- [x] Gỡ lake khỏi compose, deploy và test (#391).
- [ ] Chép bronze trong silo sang GCS rồi xóa volume `deploy_lake_data` (T010 của #391).

- [x] 2026-12-10: 83 file bronze trong silo chép sang `gs://haido-data-bronze/silo-archive/` (khớp số file và byte), volume `deploy_lake_data` đã xóa.
