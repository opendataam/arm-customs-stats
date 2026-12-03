from __future__ import annotations

import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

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
        response = get_client().get(rec["url"], headers={"Referer": config.BASE_URL})
        detected = detect_format(response.content)
        if detected == "html":
            raise ValueError(f"expected a document, received HTML ({len(response.content)} bytes)")
        target.write_bytes(response.content)
        rec["downloaded_at"] = utc_now()

    errors = []
    pending = []
    for rec in records:
        target = raw_file_path(rec)
        if force or not target.exists():
            pending.append(rec)
            continue
        with target.open("rb") as stream:
            rec["detected_format"] = detect_format(stream.read(512))
        rec["size_bytes"] = target.stat().st_size
        rec["sha256"] = sha256_file(target)
        rec.pop("error", None)
    log.info("%d cached files, %d to download", len(records) - len(pending), len(pending))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fetch_one, rec): rec for rec in pending}
        for index, future in enumerate(as_completed(futures), 1):
            rec = futures[future]
            try:
                future.result()
                target = raw_file_path(rec)
                with target.open("rb") as stream:
                    rec["detected_format"] = detect_format(stream.read(512))
                rec["size_bytes"] = target.stat().st_size
                rec["sha256"] = sha256_file(target)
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
        raise RuntimeError(f"{len(errors)} files failed; rerun the fetch command after checking the errors in files.json")
    log.info("downloaded and verified %d files", len(records))
    return records
