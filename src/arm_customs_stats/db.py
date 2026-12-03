from __future__ import annotations

import duckdb
import pandas as pd


def insert(con: duckdb.DuckDBPyConnection, table: str, records: list[dict]) -> int:
    if not records:
        return 0
    available = [row[0] for row in con.execute(f"DESCRIBE {table}").fetchall()]
    keys = set().union(*(record.keys() for record in records))
    columns = [column for column in available if column in keys]
    for start in range(0, len(records), 50_000):
        frame = pd.DataFrame.from_records(records[start:start + 50_000], columns=columns)
        con.register("_insert_frame", frame)
        con.execute(f"INSERT INTO {table} BY NAME SELECT * FROM _insert_frame")
        con.unregister("_insert_frame")
    return len(records)
