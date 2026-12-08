# Tasks: #382

**Input**: spec.md, plan.md, research.md, data-model.md.

- [x] T001 Viết và chạy test RED cho contracts, bronze, transform, serving; kiểm chứng DAG bằng Airflow thật.
- [x] T002 Cài contracts + immutable bronze + GCS/BigQuery adapters + CLI.
- [x] T003 Test SQL mart với domain reference, rồi cài dbt project.
- [x] T004 Test partition parity, rồi cài PySpark + benchmark 10.000 rows.
- [x] T005 Cài code Airflow DAG, publisher, IaC và CI; build/parse/validate local.
- [x] T006 Viết runbook/labs/Kafka ADR và ghi GREEN thật.
- [x] T008 Viết test RED cho capture theo batch, chọn manifest theo đường dẫn, runner retry/plan, evidence, workflow và gỡ Airflow (11 fail).
- [x] T009 Sửa capture, thêm runner, workflow pipeline, script cron VPS; gỡ Airflow; sửa CI ruff.
- [ ] T007 Pilot GCP, parity nguồn và warehouse, rollback và cutover production (phụ thuộc môi trường thật).
