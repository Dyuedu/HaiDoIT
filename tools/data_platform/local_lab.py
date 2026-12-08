"""No-cloud integration lab: the same dbt SQL executes on typed DuckDB inputs."""

from tools.data_platform.datasets import INPUT_SCHEMAS, input_rows


def prepare_duckdb(bundle, path):
    import duckdb
    import pyarrow as pa

    with duckdb.connect(str(path)) as conn:
        conn.execute("create schema if not exists raw")
        for name, rows in input_rows(bundle).items():
            table = pa.Table.from_pylist(rows, schema=INPUT_SCHEMAS[name])
            conn.register("_input", table)
            conn.execute(f"create or replace table raw.{name} as select * from _input")
            conn.unregister("_input")
