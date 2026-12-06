"""Ledger dùng chung giữa API và scraper. Chỉ lưu metadata cùng chi phí, không lưu prompt."""

import json
import os
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import psycopg

_CONFIG = Path(__file__).resolve().parents[1] / "config" / "extract_budget.json"
_LOCK = 12_260_108


class BudgetExhausted(RuntimeError):
    """Hết ngân sách theo ngày hoặc tháng."""


class BudgetUnavailable(RuntimeError):
    """Không giữ chỗ được, nên không gửi thêm yêu cầu khi tính năng được bật."""


@lru_cache(maxsize=1)
def _config() -> dict:
    return json.loads(_CONFIG.read_text(encoding="utf-8"))


def _dsn() -> str:
    raw = os.environ.get("HAIDO_EXTRACT_BUDGET_DATABASE_URL", "").strip()
    if not raw and os.environ.get("HAIDO_EXTRACT_BUDGET_REQUIRED") == "1":
        raise BudgetUnavailable("Chưa cấu hình ledger ngân sách.")
    return raw.replace("postgresql+psycopg://", "postgresql://", 1)


def request_token_bound(*strings: str) -> int:
    """Cận trên bảo thủ theo byte UTF-8 cộng phần bọc giao thức."""
    return sum(len(text.encode("utf-8")) for text in strings) + 256


def reserve_usage(
    channel: str, model_id: str, prompt_version: str, vocab_version: str, *,
    input_bound: int, max_tokens: int,
) -> UUID | None:
    dsn = _dsn()
    if not dsn:
        return None
    config = _config()
    price = config["models"].get(model_id)
    if not price or input_bound < 0 or max_tokens <= 0:
        raise BudgetUnavailable("Thiếu cấu hình giá hoặc giới hạn token.")
    factor = 2 if channel == "batch" else 1
    input_price = price["input_nano_usd"] // factor
    output_price = price["output_nano_usd"] // factor
    cost = input_bound * input_price + max_tokens * output_price
    day = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()
    key = uuid4()
    try:
        with psycopg.connect(dsn, connect_timeout=3, options='-c statement_timeout=3000') as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (_LOCK,))
            totals = conn.execute("""
                SELECT COALESCE(SUM(cost) FILTER (WHERE budget_day = %s), 0),
                       COALESCE(SUM(cost), 0)
                FROM haido.extract_usage WHERE budget_day >= %s AND budget_day <= %s
            """, (day, day.replace(day=1), day)).fetchone()
            assert totals is not None
            if cost + totals[0] > config["daily_nano_usd"] or cost + totals[1] > config["monthly_nano_usd"]:
                raise BudgetExhausted("Đã hết ngân sách phân tích trong kỳ.")
            conn.execute("""
                INSERT INTO haido.extract_usage
                    (id, budget_day, channel, model_id, prompt_version, vocab_version, input_price, output_price, cost)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (key, day, channel, model_id, prompt_version, vocab_version, input_price, output_price, cost))
    except psycopg.Error as exc:
        raise BudgetUnavailable("Ledger ngân sách tạm thời không ghi được.") from exc
    return key


def complete_usage(
    key: UUID | str | None, *, input_tokens: int | None, output_tokens: int | None,
) -> None:
    if key is None or input_tokens is None or output_tokens is None:
        return  # Nhà cung cấp không có số cuối: giữ nguyên cận đã đặt.
    dsn = _dsn()
    try:
        with psycopg.connect(dsn, connect_timeout=3, options='-c statement_timeout=3000') as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (_LOCK,))
            conn.execute("""
                UPDATE haido.extract_usage SET input_tokens = %s, output_tokens = %s,
                       cost = input_price * %s + output_price * %s
                WHERE id = %s AND input_tokens IS NULL AND output_tokens IS NULL
            """, (input_tokens, output_tokens, input_tokens, output_tokens, key))
    except psycopg.Error as exc:
        raise BudgetUnavailable("Ledger ngân sách tạm thời không ghi được usage.") from exc
