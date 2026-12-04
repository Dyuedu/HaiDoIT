"""#362 — MinIO (Silo) chạy riêng trên VPS: ghim image, không mở cổng, key root chỉ ở lake.env."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "deploy" / "compose.scraper.yml"
POLICY = ROOT / "deploy" / "lake-policy.json"
INIT = ROOT / "deploy" / "lake-init.sh"
LAKE_ENV_EXAMPLE = ROOT / "deploy" / "lake.env.example"
ENV_EXAMPLE = ROOT / "deploy" / ".env.example"
VPS = ROOT / "deploy" / "vps-deploy.sh"
DEPLOY = ROOT / ".github" / "workflows" / "deploy.yml"

BASH = shutil.which("bash")
needs_bash = pytest.mark.skipif(BASH is None, reason="không có bash")


def _services() -> dict:
    return yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]


def _env_files(service: dict) -> list[str]:
    value = service.get("env_file", [])
    return [value] if isinstance(value, str) else list(value)


def test_gh362_lake_ghim_tag_va_digest() -> None:
    image = _services()["lake"]["image"]
    assert image.startswith("pgsty/silo:RELEASE.")
    assert "@sha256:" in image
    assert "latest" not in image
    assert _services()["lake-init"]["image"] == image


def test_gh362_lake_khong_mo_cong_va_tat_console() -> None:
    services = _services()
    for name in ("lake", "lake-init"):
        assert "ports" not in services[name], name
    assert services["lake"]["environment"]["MINIO_BROWSER"] == "off"


def test_gh362_lake_co_healthcheck_gioi_han_bo_nho_va_volume_co_ten() -> None:
    data = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))
    lake = data["services"]["lake"]
    assert "/minio/health/live" in " ".join(lake["healthcheck"]["test"])
    assert lake["deploy"]["resources"]["limits"]["memory"]
    assert "lake_data:/data" in lake["volumes"]
    assert "lake_data" in data["volumes"]
    assert lake["restart"] == "unless-stopped"
    init = data["services"]["lake-init"]
    assert init["depends_on"]["lake"]["condition"] == "service_healthy"
    assert init["restart"] == "no"


def test_gh362_chi_lake_doc_lake_env() -> None:
    for name, service in _services().items():
        has = "lake.env" in _env_files(service)
        assert has == (name in ("lake", "lake-init")), name


def test_gh362_policy_chi_mot_bucket_khong_xoa() -> None:
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    actions: set[str] = set()
    resources: set[str] = set()
    for stmt in policy["Statement"]:
        assert stmt["Effect"] == "Allow"
        actions |= set(stmt["Action"])
        resources |= set(stmt["Resource"])
    assert actions == {"s3:GetObject", "s3:PutObject", "s3:ListBucket", "s3:GetBucketLocation"}
    assert resources == {"arn:aws:s3:::haido-lake", "arn:aws:s3:::haido-lake/*"}


def test_gh362_init_idempotent_khong_xoa() -> None:
    text = INIT.read_text(encoding="utf-8")
    assert "mb --ignore-existing" in text
    assert " rm " not in text and "--force" not in text
    assert "lake-policy.json" in text


def test_gh362_vi_du_env_khong_co_khoa_that() -> None:
    lake_env = LAKE_ENV_EXAMPLE.read_text(encoding="utf-8")
    for key in ("MINIO_ROOT_USER=", "MINIO_ROOT_PASSWORD=", "HAIDO_LAKE_ACCESS_KEY=", "HAIDO_LAKE_SECRET_KEY="):
        assert key in lake_env
    env = ENV_EXAMPLE.read_text(encoding="utf-8")
    assert "HAIDO_LAKE_ENDPOINT=http://lake:9000" in env
    assert "MINIO_ROOT" not in env


def test_gh362_workflow_chep_file_lake() -> None:
    text = DEPLOY.read_text(encoding="utf-8")
    assert "deploy/lake-init.sh" in text
    assert "deploy/lake-policy.json" in text


@needs_bash
def test_gh362_vps_bo_qua_lake_khi_thieu_lake_env(tmp_path: Path) -> None:
    shutil.copy(VPS, tmp_path / "vps-deploy.sh")
    assert BASH is not None
    result = subprocess.run(
        [BASH, "-c", "HAIDO_DEPLOY_LIB_ONLY=1; . ./vps-deploy.sh; start_lake"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "lake.env" in result.stdout
