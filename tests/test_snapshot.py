import duckdb
import pytest

from arm_customs_stats import config
from arm_customs_stats.snapshot import create_snapshot


def test_snapshot_refuses_failed_quality_gate(monkeypatch, tmp_path):
    database = tmp_path / "arm_customs_stats.duckdb"
    con = duckdb.connect(str(database))
    con.execute("CREATE TABLE qc_summary AS SELECT 'identifier_observations' AS check_name, 'FAIL' AS status, 1 AS n_issues")
    con.close()
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DUCKDB_PATH", database)
    monkeypatch.setattr(config, "SNAPSHOT_DIR", tmp_path / "snapshot")

    with pytest.raises(RuntimeError, match="failed quality checks"):
        create_snapshot()

    assert not (tmp_path / "snapshot").exists()
    assert not (tmp_path / "snapshot.building").exists()
