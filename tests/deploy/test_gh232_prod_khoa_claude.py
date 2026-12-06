"""AD-9, AD-1 — production vẫn đọc tin dán bằng model, và container api nhận khóa Claude mà không có giá trị thật trong repo (#232, #231)."""

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from haido_api.posting_read import READER_ENV

ROOT = Path(__file__).resolve().parents[2]


def _api_env(compose: str) -> dict[str, object]:
    return yaml.safe_load((ROOT / "deploy" / compose).read_text(encoding="utf-8"))["services"]["api"]["environment"]


def test_gh232_prod_van_doc_tin_dan_bang_model() -> None:
    assert _api_env("compose.prod.yml")[READER_ENV] == "model"


def test_gh232_prod_chuyen_khoa_claude_vao_container_api_tu_moi_truong_may_chu() -> None:
    value = str(_api_env("compose.prod.yml")["ANTHROPIC_API_KEY"])
    assert value.startswith("${ANTHROPIC_API_KEY") and "sk-ant" not in value  # tham chiếu, không phải giá trị


def test_gh231_prod_dat_tran_luot_tin_dan() -> None:
    assert str(_api_env("compose.prod.yml")["HAIDO_POSTING_RATE_LIMIT"]) == "10"


BASH = shutil.which("bash")
GIA_TRI_MAU = "xxxx-mau-xxxx"


def _warn(tmp_path: Path, env_text: str) -> subprocess.CompletedProcess[str]:
    shutil.copy(ROOT / "deploy" / "vps-deploy.sh", tmp_path / "vps-deploy.sh")
    (tmp_path / ".env").write_bytes(env_text.encode("utf-8"))
    assert BASH is not None
    return subprocess.run(
        [BASH, "-c", "HAIDO_DEPLOY_LIB_ONLY=1; . ./vps-deploy.sh; warn_if_no_claude_key"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(BASH is None, reason="không có bash")
@pytest.mark.parametrize("env_text", ["ANTHROPIC_API_KEY=\n", 'ANTHROPIC_API_KEY=""\n', "ANTHROPIC_API_KEY=\r\n", "OTHER=1\n"])
def test_gh232_deploy_canh_bao_khi_khoa_claude_trong_nhung_khong_dung_deploy(tmp_path: Path, env_text: str) -> None:
    result = _warn(tmp_path, env_text)
    assert result.returncode == 0, result.stderr  # không chặn deploy
    assert "ANTHROPIC_API_KEY" in result.stdout + result.stderr
    assert "read_unavailable" in result.stdout + result.stderr


@pytest.mark.skipif(BASH is None, reason="không có bash")
@pytest.mark.parametrize("env_text", [f"ANTHROPIC_API_KEY={GIA_TRI_MAU}\n", f'ANTHROPIC_API_KEY="{GIA_TRI_MAU}"\n'])
def test_gh232_deploy_co_khoa_thi_im_lang_va_khong_bao_gio_in_gia_tri(tmp_path: Path, env_text: str) -> None:
    result = _warn(tmp_path, env_text)
    assert result.returncode == 0 and result.stdout == "" and result.stderr == ""


def test_gh232_deploy_main_goi_canh_bao_khoa_claude() -> None:
    script = (ROOT / "deploy" / "vps-deploy.sh").read_text(encoding="utf-8")
    assert script.count("warn_if_no_claude_key") == 2  # định nghĩa và một lần gọi trong main
