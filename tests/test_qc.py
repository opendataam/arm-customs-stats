from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def test_qc_sql_supports_empty_schema_and_declaration_editions():
    con = duckdb.connect()
    con.execute((ROOT / "sql" / "schema.sql").read_text())
    con.execute((ROOT / "sql" / "views.sql").read_text())
    con.executemany(
        "INSERT INTO declaration_method_share VALUES (?, ?, ?, ?, ?, ?)",
        [
            (1, 2, 2025, 1, "self_declaration", 25.0),
            (1, 2, 2025, 1, "customs_broker", 75.0),
            (2, 2, 2025, 1, "self_declaration", 30.0),
            (2, 2, 2025, 1, "customs_broker", 70.0),
        ],
    )
    con.executemany(
        "INSERT INTO raw_html_cell VALUES (?, 1, 2, ?, 1, 1, ?, ?, NULL)",
        [(1, 3, "25", 25.0), (1, 4, "75", 75.0), (2, 3, "30", 30.0), (2, 4, "70", 70.0)],
    )
    con.execute((ROOT / "sql" / "qc.sql").read_text())

    assert con.execute("SELECT count(*) FROM qc_declaration_sum").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM qc_summary WHERE status = 'FAIL'").fetchone()[0] == 0
    con.close()
