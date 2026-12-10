"""#400 — Lượt đêm chạy bằng DAG haido_crawl của Airflow thay cho cron daily.sh.

daily.sh giữ nguyên lượt đầy đủ (phương án dự phòng) và có thêm chế độ `step`: mỗi task
của haido_crawl gọi một bước. Airflow gọi docker qua socket của host.
"""

import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
DEPLOY_DIR = ROOT / "deploy"
DAILY = DEPLOY_DIR / "daily.sh"
CRONTAB = DEPLOY_DIR / "crontab.txt"
CRONTAB_FALLBACK = DEPLOY_DIR / "crontab.daily-sh.txt"
VPS = DEPLOY_DIR / "vps-deploy.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "deploy.yml"
AIRFLOW = ROOT / "tools" / "data_platform" / "airflow"
DAG = AIRFLOW / "dags" / "haido_crawl.py"
SOURCES = ["zalo", "itnavi", "careerlink", "vietnamworks", "topdev", "momo", "itviec", "topcv"]

BASH = shutil.which("bash")
needs_bash = pytest.mark.skipif(BASH is None, reason="không có bash")


def _stub(path: Path, body: str) -> None:
    path.write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8", newline="\n")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


# --- DAG ------------------------------------------------------------------------------

def test_gh400_dag_moi_nguon_mot_task_co_thu_lai() -> None:
    text = DAG.read_text(encoding="utf-8")
    assert 'dag_id="haido_crawl"' in text
    assert 'schedule="0 2 * * *"' in text
    assert "is_paused_upon_creation=True" in text
    assert "catchup=False" in text
    listed = re.search(r"SOURCES = \[(.*?)\]", text, re.DOTALL).group(1)
    assert re.findall(r'"(\w+)"', listed) == SOURCES
    assert 'f"crawl_{source}"' in text
    assert re.search(r"retries=[1-9]", text)


def test_gh400_dag_goi_daily_step_va_bo_qua_khi_da_chay() -> None:
    text = DAG.read_text(encoding="utf-8")
    assert "/opt/haidoit/deploy/daily.sh step" in text
    assert "skip_on_exit_code=99" in text  # guard: daily.sh đã chạy hoặc đang chạy
    for step in ("guard", "crawl", "redact-ingest", "warehouse", "beat-two", "backup", "done"):
        assert f'"{step}' in text, step
    # Một nguồn hỏng không chặn redact/ingest; guard bỏ qua thì cả lượt bỏ qua.
    assert "TriggerRule.NONE_SKIPPED" in text
    assert "HAIDO_SNAPSHOT" in text and "HAIDO_NIGHTLY_DRY_RUN" in text


# --- compose, image -------------------------------------------------------------------

def test_gh400_scheduler_goi_duoc_docker_cua_host() -> None:
    data = yaml.safe_load((AIRFLOW / "compose.yml").read_text(encoding="utf-8"))
    sched = data["services"]["airflow-scheduler"]
    vols = sched["volumes"]
    assert "/var/run/docker.sock:/var/run/docker.sock" in vols
    # Cùng đường dẫn với host: docker compose trong container đọc .env, project "deploy".
    assert "/opt/haidoit/deploy:/opt/haidoit/deploy:ro" in vols
    assert "/opt/haidoit/logs:/opt/haidoit/logs" in vols
    assert sched["group_add"] == ["${DOCKER_GID:?set by vps-deploy.sh in .env}"]
    assert sched["environment"]["DOCKER_CONFIG"] == "/tmp/.docker"
    for name, svc in data["services"].items():
        if name != "airflow-scheduler":
            assert "/var/run/docker.sock:/var/run/docker.sock" not in (svc.get("volumes") or []), name


def test_gh400_image_airflow_co_docker_cli_va_compose() -> None:
    text = (AIRFLOW / "Dockerfile").read_text(encoding="utf-8")
    assert re.search(r"COPY --from=docker:\d+-cli /usr/local/bin/docker /usr/local/bin/docker", text)
    assert "/usr/local/libexec/docker/cli-plugins/docker-compose" in text


# --- cron -----------------------------------------------------------------------------

def _jobs(path: Path) -> list[str]:
    return [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith(("#", "CRON_TZ"))]


def test_gh400_crontab_mac_dinh_khong_chay_daily_khong_tat_airflow() -> None:
    jobs = _jobs(CRONTAB)
    assert not any("daily.sh" in j for j in jobs)
    assert not any("docker compose stop" in j for j in jobs)
    assert any("/opt/haidoit/airflow" in j and "docker compose up -d" in j for j in jobs)


def test_gh400_crontab_du_phong_giu_lich_cu() -> None:
    jobs = _jobs(CRONTAB_FALLBACK)
    assert "0 2 * * * /opt/haidoit/deploy/daily.sh" in jobs
    assert any(j.startswith("50 1 * * *") and "docker compose stop" in j for j in jobs)
    assert any(j.startswith("5 2 * * *") and "start-after-daily.sh" in j for j in jobs)


def test_gh400_workflow_chep_ca_hai_crontab() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "deploy/crontab.txt" in text and "deploy/crontab.daily-sh.txt" in text


# --- daily.sh step --------------------------------------------------------------------

def _run_daily(tmp_path: Path, *args: str, docker_exit: int = 0, busy: bool = False,
               env: dict | None = None, log_tail: str | None = None) -> tuple[subprocess.CompletedProcess, str, Path]:
    deploy = tmp_path / "deploy"
    deploy.mkdir(exist_ok=True)
    shutil.copy(DAILY, deploy / "daily.sh")
    (deploy / ".scraper-tag").write_text("sha-abc\n", encoding="utf-8", newline="\n")
    (deploy / ".warehouse-tag").write_text("sha-wh\n", encoding="utf-8", newline="\n")
    logs = tmp_path / "logs"
    logs.mkdir(exist_ok=True)
    if log_tail is not None:
        (logs / "daily-2099-01-01.log").write_text(log_tail + "\n", encoding="utf-8", newline="\n")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    calls = tmp_path / "calls.log"
    _stub(bin_dir / "docker", f'echo "docker $*" >> "{calls.as_posix()}"\nexit {docker_exit}\n')
    _stub(bin_dir / "flock", f"exit {1 if busy else 0}\n")
    assert BASH is not None
    result = subprocess.run(
        [BASH, (deploy / "daily.sh").as_posix(), *args],
        cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", check=False,
        env={**os.environ, "PATH": f"{bin_dir.as_posix()}{os.pathsep}{os.environ['PATH']}",
             "LOG_DIR": logs.as_posix(), "HAIDO_SNAPSHOT": "2099-01-01", **(env or {})},
    )
    return result, calls.read_text(encoding="utf-8") if calls.exists() else "", logs / "daily-2099-01-01.log"


@needs_bash
@pytest.mark.parametrize(("source", "service"), [("zalo", "scraper"), ("itviec", "scraper-browser"),
                                                 ("topcv", "scraper-browser"), ("momo", "scraper-browser")])
def test_gh400_step_crawl_mot_nguon_dung_service_va_strict(tmp_path: Path, source: str, service: str) -> None:
    result, calls, log = _run_daily(tmp_path, "step", "crawl", source)
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.search(rf"run --rm -e HAIDO_SNAPSHOT=2099-01-01 {service} pipeline.py crawl --strict --sources {source}\b", calls), calls
    assert "MemAvailable" in result.stdout
    # Log task (stdout) và log ngày cũ cùng có nội dung, để người vận hành đọc như trước.
    assert "crawl" in log.read_text(encoding="utf-8")


@needs_bash
def test_gh400_step_crawl_hong_thi_thoat_khac_0(tmp_path: Path) -> None:
    result, _, _ = _run_daily(tmp_path, "step", "crawl", "itviec", docker_exit=1)
    assert result.returncode == 1


@needs_bash
def test_gh400_step_nguon_la_thi_tu_choi(tmp_path: Path) -> None:
    result, calls, _ = _run_daily(tmp_path, "step", "crawl", "linkedin")
    assert result.returncode == 2
    assert calls == ""


@needs_bash
def test_gh400_step_la_thi_thoat_2(tmp_path: Path) -> None:
    result, _, _ = _run_daily(tmp_path, "step", "khong-co")
    assert result.returncode == 2


@needs_bash
def test_gh400_guard_bo_qua_khi_daily_da_xong(tmp_path: Path) -> None:
    result, _, _ = _run_daily(tmp_path, "step", "guard", log_tail="=== 2099-01-01T03:00:00+07:00 xong")
    assert result.returncode == 99


@needs_bash
def test_gh400_guard_bo_qua_khi_khoa_dang_bi_giu(tmp_path: Path) -> None:
    result, _, _ = _run_daily(tmp_path, "step", "guard", busy=True)
    assert result.returncode == 99


@needs_bash
def test_gh400_guard_cho_chay_khi_chua_co_luot_nao(tmp_path: Path) -> None:
    result, _, _ = _run_daily(tmp_path, "step", "guard")
    assert result.returncode == 0, result.stdout + result.stderr


@needs_bash
def test_gh400_step_done_ghi_xong_o_dong_cuoi(tmp_path: Path) -> None:
    result, _, log = _run_daily(tmp_path, "step", "done")
    assert result.returncode == 0
    assert "xong" in log.read_text(encoding="utf-8").splitlines()[-1]


@needs_bash
def test_gh400_step_warehouse_doc_tag_kho(tmp_path: Path) -> None:
    result, calls, _ = _run_daily(tmp_path, "step", "warehouse")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "run --rm warehouse 2099-01-01" in calls


@needs_bash
def test_gh400_dry_run_khong_chay_crawler(tmp_path: Path) -> None:
    result, calls, _ = _run_daily(tmp_path, "step", "crawl", "itviec", env={"HAIDO_NIGHTLY_DRY_RUN": "1"})
    assert result.returncode == 0, result.stdout + result.stderr
    assert "--entrypoint true" in calls and "scraper-browser" in calls
    assert "pipeline.py" not in calls


@needs_bash
def test_gh400_luot_day_du_van_khoa_va_bo_qua_khi_dag_dang_chay(tmp_path: Path) -> None:
    result, calls, log = _run_daily(tmp_path, busy=True)
    assert result.returncode == 0
    assert calls == ""
    assert "bo qua" in log.read_text(encoding="utf-8")


# --- deploy ---------------------------------------------------------------------------

def _deploy_airflow(tmp_path: Path, *, busy: bool) -> tuple[str, str]:
    shutil.copy(VPS, tmp_path / "vps-deploy.sh")
    airflow = tmp_path / "airflow"
    airflow.mkdir()
    (airflow / ".env").write_text("AIRFLOW_UID=1000\nAIRFLOW_IMAGE_TAG=sha-old\n", encoding="utf-8", newline="\n")
    sock = tmp_path / "docker.sock"
    sock.write_text("", encoding="utf-8")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "calls.log"
    _stub(bin_dir / "docker", f'echo "docker $*" >> "{calls.as_posix()}"\n'
          'if [ "$1 $2" = "compose ps" ]; then echo abc; fi\n')
    _stub(bin_dir / "flock", f"exit {1 if busy else 0}\n")
    _stub(bin_dir / "stat", "echo 988\n")
    assert BASH is not None
    result = subprocess.run(
        [BASH, "-c", f'HAIDO_DEPLOY_LIB_ONLY=1; . ./vps-deploy.sh; deploy_airflow "{airflow.as_posix()}" sha-new'],
        cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", check=False,
        env={**os.environ, "PATH": f"{bin_dir.as_posix()}{os.pathsep}{os.environ['PATH']}",
             "DOCKER_SOCK": sock.as_posix(), "LOG_DIR": tmp_path.as_posix()},
    )
    assert result.returncode == 0, result.stderr
    return (airflow / ".env").read_text(encoding="utf-8"), calls.read_text(encoding="utf-8") if calls.exists() else ""


@needs_bash
def test_gh400_deploy_ghi_docker_gid(tmp_path: Path) -> None:
    env, calls = _deploy_airflow(tmp_path, busy=False)
    assert "DOCKER_GID=988" in env
    assert "compose up -d" in calls


@needs_bash
def test_gh400_deploy_khong_tao_lai_scheduler_giua_luot_dem(tmp_path: Path) -> None:
    env, calls = _deploy_airflow(tmp_path, busy=True)
    assert "AIRFLOW_IMAGE_TAG=sha-new" in env
    assert "compose up -d" not in calls
