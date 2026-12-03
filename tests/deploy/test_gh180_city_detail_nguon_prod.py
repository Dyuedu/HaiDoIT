"""#180, #309 — chi tiết thành phố là một khóa của `SOURCE_ENV`, prod đọc `stat`, demo và loadtest theo mẫu cũ."""

from pathlib import Path

import yaml

from haido_api.routes.market import SOURCE_ENV, load_sources
from haido_api.stat_market import StatMarket

ROOT = Path(__file__).resolve().parents[2]
VAR = "HAIDO_MARKET_SOURCE_CITY_DETAIL"


def _api_env(compose: str) -> dict[str, str]:
    env = yaml.safe_load((ROOT / "deploy" / compose).read_text(encoding="utf-8"))["services"]["api"]["environment"]
    return {k: str(v) for k, v in env.items()}


def test_gh180_city_detail_la_mot_khoa_cua_source_env() -> None:
    assert SOURCE_ENV["city_detail"] == VAR


def test_gh180_prod_demo_loadtest_dat_stat_con_local_giu_fake() -> None:
    for compose in ("compose.prod.yml", "compose.demo.yml", "compose.loadtest.yml"):
        assert _api_env(compose).get(VAR) == "stat", compose
    assert _api_env("compose.local.yml").get(VAR, "fake") == "fake"


def test_gh180_prod_khong_bao_gio_dung_ban_gia() -> None:
    env = {k: v for k, v in _api_env("compose.prod.yml").items() if k in SOURCE_ENV.values()}
    assert isinstance(load_sources(env)["city_detail"], StatMarket)
