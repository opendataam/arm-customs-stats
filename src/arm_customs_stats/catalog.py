from __future__ import annotations

import json
import logging
from pathlib import Path
from urllib.parse import urljoin, urlparse

from . import config
from .http import Client
from .utils import file_id, read_json, sha256_bytes, utc_now, write_json

log = logging.getLogger(__name__)


def page_url(lang: str) -> str:
    return f"{config.BASE_URL}/{config.SITE_LANGS[lang]}/customStatisticsPage?id={config.PAGE_ID}"


def api_url(lang: str, type_id: int) -> str:
    return f"{config.BASE_URL}/{config.SITE_LANGS[lang]}/getCustomContent?typeId={type_id}"


def parse_types(html: str) -> list[dict]:
    marker = "window.types = "
    start = html.index(marker) + len(marker)
    value, _ = json.JSONDecoder().raw_decode(html[start:])
    return value


def _merge_record(target: dict, source: dict) -> None:
    for key, value in source.items():
        if key != "content" and value is not None and (target.get(key) is None or target.get(key) == ""):
            target[key] = value


def crawl(client: Client | None = None) -> dict:
    client = client or Client()
    pages = []
    types: dict[int, dict] = {}
    for lang in config.LANGS:
        url = page_url(lang)
        log.info("page %s", url)
        raw = client.get(url).content
        path = config.PAGES_DIR / f"{lang}.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        page_types = parse_types(raw.decode("utf-8"))
        for record in page_types:
            _merge_record(types.setdefault(record["id"], {"id": record["id"]}), record)
        pages.append({"lang": lang, "url": url, "fetched_at": utc_now(), "sha256": sha256_bytes(raw), "raw_file": str(path.relative_to(config.ROOT))})

    publications: dict[int, dict] = {}
    items: dict[int, dict] = {}
    files: dict[str, dict] = {}
    file_links: dict[tuple[int, str, str], dict] = {}
    for type_id in sorted(types):
        for lang in config.LANGS:
            url = api_url(lang, type_id)
            log.info("catalog type=%s lang=%s", type_id, lang)
            raw = client.get(url).content
            path = config.API_DIR / lang / f"type_{type_id}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            payload = json.loads(raw)
            for section in ("content", "archiveContent"):
                for group in payload.get(section, []):
                    pub = publications.setdefault(group["id"], {"id": group["id"], "type_id": type_id})
                    _merge_record(pub, {k: v for k, v in group.items() if k != "content"})
                    for item in group.get("content", []):
                        rec = items.setdefault(item["id"], {"id": item["id"], "publication_id": group["id"], "type_id": type_id})
                        _merge_record(rec, item)
                        rec["title_hy"] = rec.pop("title_am", rec.get("title_hy"))
                        rec["desc_hy"] = rec.pop("desc_am", rec.get("desc_hy"))
                        rec.pop("file_name_am", None)
                        rec.pop("file_path_am", None)
                        for item_lang in config.LANGS:
                            suffix = "am" if item_lang == "hy" else item_lang
                            source_path = item.get(f"file_path_{suffix}")
                            if not source_path:
                                continue
                            url_file = urljoin(config.BASE_URL, source_path)
                            fid = file_id(url_file)
                            ext = Path(urlparse(url_file).path).suffix.lower().lstrip(".")
                            files.setdefault(fid, {"file_id": fid, "url": url_file, "source_path": source_path, "ext": ext})
                            file_links[(item["id"], item_lang, fid)] = {"item_id": item["id"], "lang": item_lang, "file_id": fid}

    old_files = {r["file_id"]: r for r in read_json(config.CATALOG_DIR / "files.json", [])}
    file_rows = []
    for fid, rec in sorted(files.items()):
        for key in ("size_bytes", "sha256", "downloaded_at", "detected_format", "previous_sha256", "content_changed"):
            if key in old_files.get(fid, {}):
                rec[key] = old_files[fid][key]
        file_rows.append(rec)

    write_json(config.CATALOG_DIR / "pages.json", pages)
    write_json(config.CATALOG_DIR / "types.json", sorted(types.values(), key=lambda r: (r.get("sequence") or 0, r["id"])))
    write_json(config.CATALOG_DIR / "publications.json", sorted(publications.values(), key=lambda r: (r["type_id"], str(r.get("date")), r["id"])))
    write_json(config.CATALOG_DIR / "items.json", sorted(items.values(), key=lambda r: (r["type_id"], r["publication_id"], r["id"])))
    write_json(config.CATALOG_DIR / "files.json", file_rows)
    write_json(config.CATALOG_DIR / "file_links.json", sorted(file_links.values(), key=lambda r: (r["item_id"], r["lang"], r["file_id"])))
    summary = {"source": page_url("hy"), "fetched_at": utc_now(), "types": len(types), "publications": len(publications), "items": len(items), "files": len(files), "file_links": len(file_links)}
    write_json(config.CATALOG_DIR / "summary.json", summary)
    log.info("catalog: %s", summary)
    return summary
