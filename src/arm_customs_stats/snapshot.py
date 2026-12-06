from __future__ import annotations

import json
import logging
import os
import shutil
from pathlib import Path

import duckdb
import zstandard as zstd

from . import config
from .utils import sha256_file, utc_now, write_json

log = logging.getLogger(__name__)


def _identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _path_literal(path: Path) -> str:
    return str(path).replace("'", "''")


def _schema_and_fingerprint(con: duckdb.DuckDBPyConnection, relation: str) -> tuple[list[dict], dict]:
    columns = con.execute(f"DESCRIBE SELECT * FROM {relation}").fetchall()
    names = [_identifier(column[0]) for column in columns]
    hash_expression = "hash(" + ", ".join(names) + ")"
    rows, sum_hash, xor_hash = con.execute(
        f"SELECT count(*), sum({hash_expression}), bit_xor({hash_expression}) FROM {relation}"
    ).fetchone()
    schema = [{"name": column[0], "type": column[1]} for column in columns]
    fingerprint = {
        "rows": rows,
        "sum_hash": str(sum_hash) if sum_hash is not None else None,
        "xor_hash": str(xor_hash) if xor_hash is not None else None,
    }
    return schema, fingerprint


def _objects(con: duckdb.DuckDBPyConnection) -> list[tuple[str, str]]:
    tables = con.execute("SELECT table_name FROM duckdb_tables() WHERE schema_name = 'main' ORDER BY table_name").fetchall()
    views = con.execute("SELECT view_name FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal ORDER BY view_name").fetchall()
    return [("table", row[0]) for row in tables] + [("view", row[0]) for row in views]


def _export_parquet(con: duckdb.DuckDBPyConnection, root: Path) -> list[dict]:
    result = []
    for kind, name in _objects(con):
        relation = _identifier(name)
        source_columns = con.execute(f"DESCRIBE SELECT * FROM {relation}").fetchall()
        selections = []
        conversions = []
        for column in source_columns:
            identifier = _identifier(column[0])
            if column[1] == "HUGEINT":
                selections.append(f"CAST({identifier} AS BIGINT) AS {identifier}")
                conversions.append({"column": column[0], "from": "HUGEINT", "to": "BIGINT"})
            else:
                selections.append(identifier)
        export_relation = f"(SELECT {', '.join(selections)} FROM {relation})"
        relative = Path("parquet") / (kind + "s") / f"{name}.parquet"
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        log.info("Parquet %s %s", kind, name)
        con.execute(f"COPY (SELECT * FROM {export_relation}) TO '{_path_literal(target)}' (FORMAT PARQUET, COMPRESSION ZSTD)")
        source_schema, source_fingerprint = _schema_and_fingerprint(con, export_relation)
        parquet_relation = f"read_parquet('{_path_literal(target)}')"
        parquet_schema, parquet_fingerprint = _schema_and_fingerprint(con, parquet_relation)
        if source_schema != parquet_schema or source_fingerprint != parquet_fingerprint:
            raise RuntimeError(f"Parquet verification failed for {name}: schema or data fingerprint differs")
        result.append({
            "name": name,
            "kind": kind,
            "path": relative.as_posix(),
            "compression": "ZSTD",
            "columns": source_schema,
            "conversions": conversions,
            "fingerprint": source_fingerprint,
            "size_bytes": target.stat().st_size,
            "sha256": sha256_file(target),
        })
    return result


def _compress_database(source: Path, target: Path) -> dict:
    target.parent.mkdir(parents=True, exist_ok=True)
    compressor = zstd.ZstdCompressor(
        level=config.ZSTD_LEVEL,
        threads=4,
        write_checksum=True,
        write_content_size=True,
    )
    with source.open("rb") as input_stream, target.open("wb") as output_stream:
        compressor.copy_stream(input_stream, output_stream, size=source.stat().st_size)
    return {
        "path": target.name,
        "format": "zstd",
        "level": config.ZSTD_LEVEL,
        "size_bytes": target.stat().st_size,
        "sha256": sha256_file(target),
    }


def _publish_directory(source: Path, target: Path) -> None:
    backup = target.with_name(target.name + ".previous")
    if backup.exists():
        shutil.rmtree(backup)
    moved_old = False
    try:
        if target.exists():
            os.replace(target, backup)
            moved_old = True
        os.replace(source, target)
    except Exception:
        if moved_old and not target.exists() and backup.exists():
            os.replace(backup, target)
        raise
    if backup.exists():
        shutil.rmtree(backup)


def create_snapshot() -> dict:
    if not config.DUCKDB_PATH.exists():
        raise SystemExit("database not built: run the build command first")
    source_hash = sha256_file(config.DUCKDB_PATH)
    source_size = config.DUCKDB_PATH.stat().st_size
    temporary = config.DATA_DIR / "snapshot.building"
    if temporary.exists():
        shutil.rmtree(temporary)
    temporary.mkdir(parents=True)
    try:
        con = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
        con.execute("PRAGMA threads=4")
        try:
            failed = con.execute("SELECT check_name FROM qc_summary WHERE status = 'FAIL'").fetchall()
            if failed:
                raise RuntimeError("cannot publish a snapshot with failed quality checks: " + ", ".join(row[0] for row in failed))
            objects = _export_parquet(con, temporary)
            core_rows = {
                table: con.execute(f"SELECT count(*) FROM {_identifier(table)}").fetchone()[0]
                for table in ("meta_file", "raw_table_cell", "observation")
            }
            duckdb_version = con.execute("SELECT version()").fetchone()[0]
        finally:
            con.close()
        compressed = _compress_database(config.DUCKDB_PATH, temporary / config.COMPRESSED_DUCKDB_PATH.name)
        manifest = {
            "snapshot_version": 1,
            "created_at": utc_now(),
            "source_database": {
                "name": config.DUCKDB_PATH.name,
                "duckdb_version": duckdb_version,
                "size_bytes": source_size,
                "sha256": source_hash,
            },
            "database": compressed,
            "zstandard_library": zstd.__version__,
            "parquet_compression": "ZSTD",
            "parquet_objects": objects,
            "total_parquet_bytes": sum(item["size_bytes"] for item in objects),
            "validation": {
                "parquet": "schema, row count and order-independent row-hash fingerprint matched after documented portability casts",
                "core_rows": core_rows,
                "duckdb_roundtrip": "pending",
            },
        }
        write_json(temporary / "manifest.json", manifest)
        roundtrip = config.DATA_DIR / "snapshot_roundtrip.duckdb"
        try:
            decompress_database(roundtrip, force=True, snapshot_dir=temporary)
        finally:
            roundtrip.unlink(missing_ok=True)
            roundtrip.with_name(roundtrip.name + ".wal").unlink(missing_ok=True)
        manifest["validation"]["duckdb_roundtrip"] = "decompressed SHA-256 matched and DuckDB opened the restored database"
        write_json(temporary / "manifest.json", manifest)
        if sha256_file(config.DUCKDB_PATH) != source_hash:
            raise RuntimeError("source DuckDB changed while the snapshot was being created")
        _publish_directory(temporary, config.SNAPSHOT_DIR)
        log.info(
            "snapshot published: %d Parquet objects (%.1f MiB), DuckDB Zstandard %.1f MiB",
            len(objects),
            manifest["total_parquet_bytes"] / 1024**2,
            compressed["size_bytes"] / 1024**2,
        )
        return manifest
    except Exception:
        if temporary.exists():
            shutil.rmtree(temporary)
        raise


def decompress_database(
    output: Path | None = None,
    force: bool = False,
    snapshot_dir: Path | None = None,
) -> Path:
    output = output or config.DUCKDB_PATH
    snapshot_dir = snapshot_dir or config.SNAPSHOT_DIR
    manifest = json.loads((snapshot_dir / "manifest.json").read_text(encoding="utf-8"))
    compressed_path = snapshot_dir / manifest["database"]["path"]
    if output.exists() and not force:
        raise FileExistsError(f"{output} already exists; use --force to replace the generated database")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.stem + ".building.duckdb")
    temporary.unlink(missing_ok=True)
    try:
        decompressor = zstd.ZstdDecompressor()
        with compressed_path.open("rb") as input_stream, temporary.open("wb") as output_stream:
            decompressor.copy_stream(input_stream, output_stream)
        expected = manifest["source_database"]
        if temporary.stat().st_size != expected["size_bytes"] or sha256_file(temporary) != expected["sha256"]:
            raise RuntimeError("decompressed DuckDB size or SHA-256 does not match the snapshot manifest")
        con = duckdb.connect(str(temporary), read_only=True)
        try:
            for table, expected_rows in manifest["validation"]["core_rows"].items():
                actual = con.execute(f"SELECT count(*) FROM {_identifier(table)}").fetchone()[0]
                if actual != expected_rows:
                    raise RuntimeError(f"restored {table} has {actual} rows, expected {expected_rows}")
        finally:
            con.close()
        os.replace(temporary, output)
        log.info("restored %s from %s", output, compressed_path)
        return output
    finally:
        temporary.unlink(missing_ok=True)
        temporary.with_name(temporary.name + ".wal").unlink(missing_ok=True)
