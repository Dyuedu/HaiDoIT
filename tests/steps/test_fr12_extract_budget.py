import pytest

from haido_core.extract_budget import BudgetExhausted, complete_usage, reserve_usage


def test_fr12_budget_rejects_overbooking_and_records_metadata(pg_engine, pg_url, monkeypatch) -> None:
    monkeypatch.setenv("HAIDO_EXTRACT_BUDGET_DATABASE_URL", pg_url.replace("+psycopg", ""))
    key = reserve_usage("cv", "claude-haiku-5-5", "p", "v", input_bound=100, max_tokens=1_600_000)
    assert key is not None
    with pytest.raises(BudgetExhausted):
        reserve_usage("posting", "claude-haiku-5-5", "p", "v", input_bound=50, max_tokens=600_000)
    complete_usage(key, input_tokens=99, output_tokens=120)
    second = reserve_usage("batch", "claude-haiku-5-5", "p", "v", input_bound=50, max_tokens=600_000)
    assert second is not None
    with pg_engine.connect() as conn:
        rows = conn.exec_driver_sql("""
            SELECT channel, model_id, prompt_version, vocab_version, input_tokens, output_tokens
            FROM haido.extract_usage ORDER BY channel
        """).all()
    assert rows == [("batch", "claude-haiku-5-5", "p", "v", None, None),
                    ("cv", "claude-haiku-5-5", "p", "v", 99, 120)]
