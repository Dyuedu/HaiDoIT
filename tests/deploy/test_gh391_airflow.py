"""#391 — Airflow, GCS, BigQuery, dbt, Dataproc thay data lake MinIO.

Image Airflow build trên Actions; deploy chép DAG, dbt, Spark và bronze.py lên VPS.
Airflow tắt trong lúc daily.sh crawl (VPS 3,8 GB) và bật lại khi daily.lock được nhả.
"""

import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
DEPLOY_DIR = ROOT / "deploy"
DAILY = DEPLOY_DIR / "daily.sh"
SCRAPER_COMPOSE = DEPLOY_DIR / "compose.scraper.yml"
CRONTAB = DEPLOY_DIR / "crontab.txt"
VPS = DEPLOY_DIR / "vps-deploy.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "deploy.yml"
AIRFLOW = ROOT / "tools" / "data_platform" / "airflow"
DAGS = AIRFLOW / "dags"

BASH = shutil.which("bash")
needs_bash = pytest.mark.skipif(BASH is None, reason="không có bash")


def _workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


# --- data lake MinIO đã gỡ -------------------------------------------------------------

def test_daily_khong_con_buoc_bronze() -> None:
    assert "pipeline.py bronze" not in DAILY.read_text(encoding="utf-8")


def test_compose_scraper_khong_con_lake() -> None:
    data = yaml.safe_load(SCRAPER_COMPOSE.read_text(encoding="utf-8"))
    assert "lake" not in data["services"]
    assert "lake-init" not in data["services"]
    assert "lake_data" not in (data.get("volumes") or {})


def test_file_lake_da_xoa_va_workflow_khong_chep() -> None:
    for name in ("lake-init.sh", "lake-policy.json", "lake.env.example"):
        assert not (DEPLOY_DIR / name).exists(), name
    assert "lake" not in WORKFLOW.read_text(encoding="utf-8")
    assert "HAIDO_LAKE" not in (DEPLOY_DIR / ".env.example").read_text(encoding="utf-8")
    assert "start_lake" not in VPS.read_text(encoding="utf-8")


# --- image và deploy -----------------------------------------------------------------

def test_workflow_build_image_airflow_va_chay_khi_doi_file_airflow() -> None:
    wf = _workflow()
    apps = {m["app"]: m["dockerfile"] for m in wf["jobs"]["build"]["strategy"]["matrix"]["include"]}
    assert apps["airflow"] == "tools/data_platform/airflow/Dockerfile"
    paths = wf[True]["push"]["paths"] if True in wf else wf["on"]["push"]["paths"]
    assert "tools/data_platform/airflow/**" in paths


def test_workflow_chep_dag_dbt_spark_bronze_va_cluster() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    for part in ("tools/data_platform/airflow", "scraper/bronze.py", "haido_core/domain/cluster.py"):
        assert part in text, part


def test_compose_airflow_dung_image_ghcr_khong_build_tren_vps() -> None:
    data = yaml.safe_load((AIRFLOW / "compose.yml").read_text(encoding="utf-8"))
    for name, service in data["services"].items():
        assert "build" not in service, name
        if name.startswith("airflow-") and name != "airflow-db":
            assert service["image"].startswith("ghcr.io/dyuedu/haidoit-airflow:"), name
        for port in service.get("ports", []):
            assert str(port).startswith("127.0.0.1:"), (name, port)


def test_vps_keo_va_don_image_airflow() -> None:
    text = VPS.read_text(encoding="utf-8")
    assert "ghcr.io/dyuedu/haidoit-airflow" in text
    apps_line = next(line for line in text.splitlines() if line.startswith("APP_IMAGES="))
    assert "AIRFLOW_IMAGE" in apps_line


# --- tắt khi crawl, bật lại sau ---------------------------------------------------------

def test_crontab_dung_truoc_crawl_va_bat_lai_sau() -> None:
    # Từ #400 lịch này chỉ còn ở crontab dự phòng; mặc định lượt đêm chạy bằng DAG haido_crawl.
    fallback = DEPLOY_DIR / "crontab.daily-sh.txt"
    lines = [line for line in fallback.read_text(encoding="utf-8").splitlines() if "airflow" in line]
    stop = next(line for line in lines if "docker compose stop" in line)
    start = next(line for line in lines if "start-after-daily.sh" in line)
    assert stop.startswith("50 1 * * *")
    assert start.startswith("5 2 * * *")
    assert "/opt/haidoit/airflow" in stop and "/opt/haidoit/airflow" in start


def test_start_after_daily_cho_lock_roi_up_image_moi() -> None:
    text = (AIRFLOW / "start-after-daily.sh").read_text(encoding="utf-8")
    assert "flock" in text and "daily.lock" in text
    assert "docker compose up -d" in text


def _fake_docker(tmp_path: Path, scheduler_running: bool) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    docker = bin_dir / "docker"
    ps_out = "abc123" if scheduler_running else ""
    docker.write_text(
        "#!/usr/bin/env bash\n"
        f'echo "docker $*" >> "{(tmp_path / "calls.log").as_posix()}"\n'
        f'if [ "$1 $2" = "compose ps" ]; then echo "{ps_out}"; fi\n',
        encoding="utf-8",
    )
    docker.chmod(docker.stat().st_mode | stat.S_IEXEC)
    return bin_dir


def _deploy_airflow(tmp_path: Path, scheduler_running: bool) -> tuple[str, str]:
    shutil.copy(VPS, tmp_path / "vps-deploy.sh")
    airflow = tmp_path / "airflow"
    airflow.mkdir()
    (airflow / ".env").write_text("AIRFLOW_JWT_SECRET=s\nAIRFLOW_UID=1000\nAIRFLOW_IMAGE_TAG=sha-old\n", encoding="utf-8")
    bin_dir = _fake_docker(tmp_path, scheduler_running)
    assert BASH is not None
    result = subprocess.run(
        [BASH, "-c", f'HAIDO_DEPLOY_LIB_ONLY=1; . ./vps-deploy.sh; deploy_airflow "{airflow.as_posix()}" sha-new'],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PATH": f"{bin_dir.as_posix()}{os.pathsep}{os.environ['PATH']}"},
        check=False,
    )
    assert result.returncode == 0, result.stderr
    calls = (tmp_path / "calls.log").read_text(encoding="utf-8") if (tmp_path / "calls.log").exists() else ""
    return (airflow / ".env").read_text(encoding="utf-8"), calls


@needs_bash
def test_deploy_airflow_ghi_tag_moi_giu_bien_khac(tmp_path: Path) -> None:
    env, _ = _deploy_airflow(tmp_path, scheduler_running=True)
    assert "AIRFLOW_IMAGE_TAG=sha-new" in env
    assert "sha-old" not in env
    assert "AIRFLOW_JWT_SECRET=s" in env and "AIRFLOW_UID=1000" in env


@needs_bash
def test_deploy_airflow_dang_chay_thi_up_lai(tmp_path: Path) -> None:
    _, calls = _deploy_airflow(tmp_path, scheduler_running=True)
    assert "compose up -d" in calls


@needs_bash
def test_deploy_airflow_dang_tat_thi_khong_bat(tmp_path: Path) -> None:
    # Đang trong giờ crawl: cron đã tắt Airflow, start-after-daily.sh sẽ bật bằng image mới.
    _, calls = _deploy_airflow(tmp_path, scheduler_running=False)
    assert "compose up" not in calls


# --- DAG -------------------------------------------------------------------------------

def test_moi_dag_bao_loi_qua_callback() -> None:
    assert "def notify_failure" in (DAGS / "haido_lib.py").read_text(encoding="utf-8")
    for dag in ("haido_daily.py", "haido_backfill.py", "haido_spark_dedupe.py"):
        assert "on_failure_callback" in (DAGS / dag).read_text(encoding="utf-8"), dag


def test_bronze_chi_doc_redacted_va_seen() -> None:
    text = (DAGS / "haido_lib.py").read_text(encoding="utf-8")
    assert "/data/redacted" in text and "/data/seen" in text
    assert "/data/raw" not in text


def test_scheduler_cho_api_server_khoe() -> None:
    """Bật lại sau crawl: scheduler chạy task ngay, nên api-server (Execution API) phải sẵn sàng trước."""
    services = yaml.safe_load((ROOT / "tools/data_platform/airflow/compose.yml").read_text(encoding="utf-8"))["services"]
    assert "healthcheck" in services["airflow-api"]
    assert services["airflow-scheduler"]["depends_on"]["airflow-api"]["condition"] == "service_healthy"
