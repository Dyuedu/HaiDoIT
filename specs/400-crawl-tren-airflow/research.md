# Research: #400

| Nguồn | Lấy gì | Không lấy gì, vì sao |
|---|---|---|
| [apache/airflow `docker-compose.yaml` @ f3b4fec](https://github.com/apache/airflow/blob/f3b4fec993aa879e013819d3d07e499dd0b4cf7d/airflow-core/docs/howto/docker-compose/docker-compose.yaml) | Mẫu `user: "${AIRFLOW_UID}:0"`, gắn thêm nhóm bằng `group_add` thay vì chạy root | — |
| [apache/airflow providers docker `DockerOperator` @ f3b4fec](https://github.com/apache/airflow/blob/f3b4fec993aa879e013819d3d07e499dd0b4cf7d/providers/docker/src/airflow/providers/docker/operators/docker.py) | Cách chuẩn: mount `/var/run/docker.sock` vào worker để chạy container cạnh Airflow | Không dùng DockerOperator: phải chép lại image, env_file, volume, shm, giới hạn RAM đang nằm ở `compose.scraper.yml`; gọi `docker compose run` qua `daily.sh step` giữ một nguồn sự thật cho cả cron và Airflow |
| [docker-library/docker `29/cli`](https://github.com/docker-library/docker) (image `docker:29-cli`, đã kiểm trên VPS: `/usr/local/bin/docker` 29.10.1, `/usr/local/libexec/docker/cli-plugins/docker-compose`) | Chép hai binary tĩnh vào image Airflow (`COPY --from`) | Không cài `docker-ce-cli` từ apt: thêm kho apt và vài chục MB phụ thuộc |

Số đo tự làm trên VPS (10/12/2026): Airflow rảnh 515 MB (`docker stats`); trigger rule có trong 3.4.0: `none_skipped`, `all_done_min_one_success`…; Docker Engine 29.9.3 (API 1.56), nhóm socket `docker` GID 988.
