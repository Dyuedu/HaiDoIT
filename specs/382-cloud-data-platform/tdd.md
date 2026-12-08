# TDD #382

## 2026-12-08

Stack: pytest riêng cho data_platform; không thay cấu hình tests/ của ứng dụng.

RED: `python -m pytest -c tools/data_platform/pytest.ini tools/data_platform/tests -q`: exit 1, 3 collection errors vì chưa có bronze/control/transform. Tên package ban đầu ở gốc, sau đó chuyển xuống tools/ để giữ AC #369.

Hành vi: identity, immutable manifest, checksum, retry/replay, quarantine, Spark/Python parity, NULL/rỗng kỹ năng, SQL parity, publish và cutover fail-closed.

Các vòng RED bổ sung trước implementation:
- Cloud adapter, warehouse, dbt lab, serving: collection errors vì module chưa có.
- Cost pilot: thiếu module costs.
- Legacy bootstrap: build_snapshot chưa có baseline argument.
- Membership: mất event của phiên bản nội dung cùng URL, 1 failed / 3 passed.
- Payload quality: company dạng số gây AttributeError, 1 failed / 4 passed.
- Đại diện ngoài cửa sổ với luật cũ: KeyError obsolete-role; sửa bằng tái sử dụng `_stored_or_fresh` của bước aggregate hiện có.
- Silver envelope: thiếu validator; thêm kiểm tra đủ event IDs và nguyên vẹn tất cả cột envelope sau Spark.

GREEN cuối:
- `pytest -c tools/data_platform/pytest.ini tools/data_platform/tests -m 'not spark'` với PostgreSQL thật: **26 passed, 1 deselected**, 37,37 giây; JUnit local `tools/data_platform/.local/verified-core.xml`.
- Spark official image: **1 passed**, kiểm tra partitions 1/3, duplicate/content versions và quarantine.
- dbt: **6 models, 14 data tests** trên DuckDB; reference corruption làm build đỏ. BigQuery adapter parse thành công offline, incremental MERGE đủ grain.
- Publisher conflict/retry/rollback và bridge so với legacy PostgreSQL: xanh.
- Hai image build; Airflow 8 nguồn 27 daily tasks / 2 replay tasks; Terraform validate, Ruff và 10 architecture gates xanh.
- 10.000 input synthetic: 9.000 facts / 806 extraction / 9.000 members / 0 quarantine; Spark exit 0, History UI đọc được event log.

Regression sản phẩm: 2.134 passed / 412 skipped / 2 lỗi Bash Windows; 18 test Bash liên quan chạy Linux đều xanh. Chi tiết và giới hạn tại `docs/data-platform/verification.md`. Cloud/production chưa chạy vì thiếu project/ADC và tài nguyên VPS chưa đạt mốc Airflow.

## 2026-12-08 (đợt 2) — điều phối cho VPS 4 GB, sửa capture

Lý do: SSH VPS cho thấy 2 vCPU / 3,8 GB, lúc crawl còn khoảng 950 MB trống, không đủ cho Airflow. Người dùng chọn hướng 1: cron VPS chỉ capture/export, GitHub Actions điều phối phần cloud. Kèm sửa hai lỗi review: capture đóng băng cả lịch sử do crawler ghi nối thêm, và CI ruff trỏ thư mục `data_platform` không còn tồn tại.

Lệnh: `tools/data_platform/.venv/Scripts/python.exe -m pytest -c tools/data_platform/pytest.ini tools/data_platform/tests -m "not spark" -q`.

Hành vi mới (`tests/test_orchestration.py`): capture hai batch chỉ giữ dòng của batch sau; chọn manifest theo ngày từ đường dẫn, bỏ object chưa có manifest; `manifests_until` không lấy ngày tương lai; runner retry với attempt mới và bỏ cuộc sau số lần cho phép; `plan_dates` mặc định hôm nay, chặn quá 31 ngày và ngày tương lai; evidence đọc từ file hoặc gs://; workflow có schedule + dispatch, WIF, thứ tự plan → load → build → publish, replay tuần tự; Airflow đã gỡ và đường dẫn ruff trong CI tồn tại; script VPS chỉ capture/export; Spark là opt-in.

RED: **11 failed** trong 0,29 giây. Capture trả về `['https://zalo.example/old']` thay vì `['https://zalo.example/new']` (lỗi thật). Các test còn lại fail vì chưa có `snapshot_manifests`, `manifests_until`, `runner`, `read_evidence`, `silver_history`, workflow pipeline, `vps/capture.sh`, và thư mục `airflow/` còn tồn tại.

GREEN:
- Không PostgreSQL: **35 passed, 2 skipped, 1 deselected** (21 giây).
- PostgreSQL 17 trong Docker, `alembic upgrade head` + `init-serving`: **37 passed, 1 deselected** (38 giây).
- `ruff check` + `ruff format --check tools/data_platform`: sạch. `bash -n tools/data_platform/vps/capture.sh`: OK.
- Chưa chạy: workflow trên GitHub thật (chưa có project/WIF), Spark container (không đổi `spark_job.py`), script cron trên VPS.
