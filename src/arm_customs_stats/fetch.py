from __future__ import annotations

import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from . import config
from .http import Client
from .utils import raw_file_path, read_json, sha256_file, utc_now, write_json

log = logging.getLogger(__name__)


def detect_format(data: bytes) -> str:
    start = data[:512].lstrip().lower()
    if data.startswith(b"%PDF"):
        return "pdf"
    if data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "ole"
    if data.startswith(b"PK\x03\x04"):
        return "zip"
    if start.startswith((b"<?xml", b"<workbook")):
        return "xml"
    if start.startswith((b"<!doctype html", b"<html")) or b"<html" in start:
        return "html"
    return "unknown"


def _metadata(path: Path) -> dict:
    with path.open("rb") as stream:
        detected = detect_format(stream.read(512))
    if detected in ("html", "unknown"):
        raise ValueError(f"expected a document, detected {detected} ({path.stat().st_size} bytes)")
    return {"detected_format": detected, "size_bytes": path.stat().st_size, "sha256": sha256_file(path)}


def _record_new_content(rec: dict, previous_sha256: str | None) -> None:
    if previous_sha256 and previous_sha256 != rec["sha256"]:
        rec["previous_sha256"] = previous_sha256
        rec["content_changed"] = True
        log.warning("source content changed at stable URL %s: %s -> %s", rec["url"], previous_sha256, rec["sha256"])
    else:
        rec.pop("previous_sha256", None)
        rec.pop("content_changed", None)


def download(force: bool = False, workers: int = 4) -> list[dict]:
    path = config.CATALOG_DIR / "files.json"
    records = read_json(path, [])
    if not records:
        raise SystemExit("data/catalog/files.json is empty: run the catalog command first")
    local = threading.local()

    def get_client() -> Client:
        if not hasattr(local, "client"):
            local.client = Client(delay=0.3)
        return local.client

    def fetch_one(rec: dict) -> None:
        target = raw_file_path(rec)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + ".part")
        temporary.unlink(missing_ok=True)
        try:
            response = get_client().get(rec["url"], headers={"Referer": config.BASE_URL})
            temporary.write_bytes(response.content)
            previous_sha256 = rec.get("sha256")
            metadata = _metadata(temporary)
            temporary.replace(target)
            rec.update(metadata)
            rec["downloaded_at"] = utc_now()
            _record_new_content(rec, previous_sha256)
        finally:
            temporary.unlink(missing_ok=True)

    errors = []
    pending = []
    for rec in records:
        target = raw_file_path(rec)
        if force or not target.exists():
            pending.append(rec)
            continue
        try:
            metadata = _metadata(target)
            if rec.get("size_bytes") is not None and rec["size_bytes"] != metadata["size_bytes"]:
                raise ValueError(f"cached size mismatch: catalog={rec['size_bytes']}, actual={metadata['size_bytes']}")
            if rec.get("sha256") and rec["sha256"] != metadata["sha256"]:
                raise ValueError("cached SHA-256 differs from the catalog; use fetch --force to replace the local file")
            rec.update(metadata)
            rec.pop("error", None)
        except Exception as exc:  # noqa: BLE001
            log.error("cached file failed %s: %s", rec["url"], exc)
            rec["error"] = str(exc)
            errors.append((rec["file_id"], str(exc)))
    log.info("%d cached files, %d to download", len(records) - len(pending), len(pending))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fetch_one, rec): rec for rec in pending}
        for index, future in enumerate(as_completed(futures), 1):
            rec = futures[future]
            try:
                future.result()
                rec.pop("error", None)
                log.info("download %d/%d %s", index, len(pending), rec["url"])
            except Exception as exc:  # noqa: BLE001
                log.error("failed %s: %s", rec["url"], exc)
                rec["error"] = str(exc)
                errors.append((rec["file_id"], str(exc)))
            if index % 25 == 0:
                write_json(path, records)
    write_json(path, records)
    if errors:
        raise RuntimeError(f"{len(errors)} files failed; rerun fetch after checking the errors in files.json")
    log.info("downloaded and verified %d files", len(records))
    return records
