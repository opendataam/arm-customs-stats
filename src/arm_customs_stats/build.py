from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path

import duckdb

from . import config
from .db import insert
from .parsers.context import extract_observations, parse_integer, parse_number
from .parsers.documents import read_document, read_pdf_tables
from .parsers.excel import read_workbook
from .parsers.html_tables import html_cells
from .parsers.inline import parse_notes, parse_quarterly
from .translations import Translator, detect_lang, norm
from .translations_store import apply_translations
from .utils import raw_file_path, read_json, sha256_file

log = logging.getLogger(__name__)


class Registry:
    def __init__(self, translator: Translator):
        self.translator = translator
        self.labels: dict[str, dict] = {}
        self.label_ids: dict[tuple[str, str], str] = {}
        self.contexts: dict[str, tuple[str, ...]] = {}

    def __call__(self, text: str | None) -> str | None:
        if not text:
            return None
        text = re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()
        lang = detect_lang(text)
        key = (lang, norm(text))
        if key in self.label_ids:
            return self.label_ids[key]
        label_id = "l" + hashlib.sha256((lang + "\0" + norm(text)).encode()).hexdigest()[:16]
        self.label_ids[key] = label_id
        self.labels[label_id] = {"label_id": label_id, "source_text": text, "source_lang": lang}
        return label_id

    def text(self, label_id: str) -> str:
        return self.labels[label_id]["source_text"]

    def context(self, label_ids: list[str]) -> str | None:
        ids = tuple(dict.fromkeys(label_id for label_id in label_ids if label_id))
        if not ids:
            return None
        context_id = "c" + hashlib.sha256("\0".join(ids).encode()).hexdigest()[:16]
        self.contexts[context_id] = ids
        return context_id

    def finalize(self, con) -> None:
        labels = []
        for record in self.labels.values():
            row = {"label_id": record["label_id"], "source_lang": record["source_lang"], "translation_method": "untranslated"}
            row[f"text_{record['source_lang']}"] = record["source_text"]
            labels.append(row)
        insert(con, "dim_label", labels)
        contexts, links = [], []
        for context_id, ids in self.contexts.items():
            contexts.append({"context_id": context_id})
            for sequence, label_id in enumerate(ids, 1):
                links.append({"context_id": context_id, "sequence": sequence, "label_id": label_id})
        insert(con, "dim_context", contexts)
        insert(con, "dim_context_label", links)
        apply_translations(con, self.translator)
        log.info("labels=%d contexts=%d", len(labels), len(contexts))


def validate_raw_file(record: dict, path: Path) -> None:
    if record.get("size_bytes") is not None and path.stat().st_size != record["size_bytes"]:
        raise ValueError(f"size mismatch for {record['file_id']}: catalog={record['size_bytes']}, actual={path.stat().st_size}")
    if record.get("sha256") and sha256_file(path) != record["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {record['file_id']}")


def _year(value) -> int | None:
    match = re.search(r"(?:19|20)\d\d", str(value or ""))
    return int(match.group()) if match else None


def _load_reference(con) -> None:
    for table in ("dim_country", "dim_country_alias", "dim_hs", "dim_hs_section"):
        path = config.DATA_DIR / "reference" / f"{table}.csv"
        con.execute(f"INSERT INTO {table} SELECT * FROM read_csv_auto(?, header = true)", [str(path)])


def _metadata(con, registry: Registry) -> tuple[list[dict], dict[int, dict], dict[str, int], dict[str, str]]:
    insert(con, "meta_language", [
        {"lang": "hy", "site_code": "am", "name_en": "Armenian", "name_native": "Հայերեն"},
        {"lang": "ru", "site_code": "ru", "name_en": "Russian", "name_native": "Русский"},
        {"lang": "en", "site_code": "en", "name_en": "English", "name_native": "English"},
    ])
    insert(con, "meta_page", read_json(config.CATALOG_DIR / "pages.json", []))
    types = read_json(config.CATALOG_DIR / "types.json", [])
    type_by_id = {row["id"]: row for row in types}
    insert(con, "meta_type", [{"type_id": row["id"], "sequence": row.get("sequence"), "title_hy": row.get("title_am"), "title_ru": row.get("title_ru"), "title_en": row.get("title_en")} for row in types])
    publications = read_json(config.CATALOG_DIR / "publications.json", [])
    insert(con, "meta_publication", [{"publication_id": row["id"], "type_id": row["type_id"], "department_id": int(row["department_id"]) if row.get("department_id") else None, "date_label": str(row.get("date")) if row.get("date") is not None else None, "year": _year(row.get("date")), "is_archive": str(row.get("is_archive")) == "1", "created_at": row.get("created_at"), "updated_at": row.get("updated_at")} for row in publications])
    publication_by_id = {row["id"]: row for row in publications}
    items = read_json(config.CATALOG_DIR / "items.json", [])
    item_rows = []
    for row in items:
        title_hy = row.get("title_hy")
        html_type = type_by_id[row["type_id"]] if not title_hy and row["type_id"] in (10, 11, 12) else None
        if html_type:
            title_hy = html_type.get("title_am")
            translated_ru, translated_en = html_type.get("title_ru"), html_type.get("title_en")
        else:
            _translated_hy, translated_ru, translated_en, _ = registry.translator.translate(title_hy, "hy") if title_hy else (None, None, None, "")
        item_rows.append({"item_id": row["id"], "publication_id": row["publication_id"], "type_id": row["type_id"], "title_hy": title_hy, "title_ru": row.get("title_ru") or translated_ru, "title_en": row.get("title_en") or translated_en, "desc_hy": row.get("desc_hy"), "desc_ru": row.get("desc_ru"), "desc_en": row.get("desc_en"), "created_at": row.get("created_at"), "updated_at": row.get("updated_at")})
    insert(con, "meta_item", item_rows)
    links = read_json(config.CATALOG_DIR / "file_links.json", [])
    insert(con, "meta_item_file", links)
    file_to_item = {link["file_id"]: link["item_id"] for link in links}
    file_to_lang = {link["file_id"]: link["lang"] for link in links}
    return items, publication_by_id, file_to_item, file_to_lang


def _html(con, items: list[dict], publications: dict[int, dict], registry: Registry) -> None:
    raw, quarterly, notes, audit = [], [], [], []
    for item in items:
        markup = item.get("desc_hy")
        if not markup:
            continue
        for cell in html_cells(markup):
            parsed = parse_number(cell["text"])
            if item["type_id"] == 11 and parsed is not None:
                integer_value = parse_integer(cell["text"])
                if integer_value is not None:
                    parsed = (float(integer_value), None)
            raw.append({"item_id": item["id"], **cell, "text_hy": cell["text"], "value_number": parsed[0] if parsed else None, "label_id": registry(cell["text"])})
        year = _year(publications[item["publication_id"]].get("date"))
        if item["type_id"] in (10, 11):
            quarterly.extend(parse_quarterly(item, year, audit))
        elif item["type_id"] == 12:
            notes.extend(parse_notes(item, year, registry.translator, audit))
    insert(con, "raw_html_cell", raw)
    insert(con, "qc_html_row", audit)
    insert(con, "declaration_method_share", [row for row in quarterly if "method" in row])
    insert(con, "inspection_stat", [row for row in quarterly if "inspection_cases" in row])
    insert(con, "trade_facilitation_note", notes)


def _table_data(con, record: dict, sheets, item_id: int, registry: Registry, start_id: int, default_year: int | None = None, default_flow: str | None = None):
    observations, sheet_rows = [], []
    observation_id = start_id
    for sheet in sheets:
        raw_rows = [{"file_id": record["file_id"], "sheet_index": sheet.index, "row_num": cell.row, "col_num": cell.col, "text_raw": cell.text_raw, "text_clean": cell.text_clean, "value_number": cell.value_number, "value_bool": cell.value_bool, "cell_type": cell.cell_type, "formula": cell.formula, "label_id": registry(cell.text_clean)} for cell in sheet.cells]
        insert(con, "raw_table_cell", raw_rows)
        parsed = extract_observations(sheet, registry, registry.context)
        for row in parsed:
            observation_id += 1
            row["year"] = row["year"] or default_year
            if default_flow and row["flow"] in (None, "total"):
                row["flow"] = default_flow
            observations.append({"observation_id": observation_id, "file_id": record["file_id"], "sheet_index": sheet.index, "item_id": item_id, **row})
        sheet_rows.append({"file_id": record["file_id"], "sheet_index": sheet.index, "sheet_name": sheet.name, "state": sheet.state, "n_rows": max((c.row for c in sheet.cells), default=0), "n_cols": max((c.col for c in sheet.cells), default=0), "n_cells": len(sheet.cells), "n_numeric_cells": sum(c.value_number is not None for c in sheet.cells), "n_observations": len(parsed)})
    insert(con, "meta_sheet", sheet_rows)
    return observations, observation_id


def build() -> Path:
    files = read_json(config.CATALOG_DIR / "files.json", [])
    missing = [row["file_id"] for row in files if not raw_file_path(row).exists()]
    if missing:
        raise SystemExit(f"{len(missing)} source files are missing: run the fetch command first")
    integrity_errors = []
    for record in files:
        try:
            validate_raw_file(record, raw_file_path(record))
        except ValueError as exc:
            integrity_errors.append(str(exc))
    if integrity_errors:
        raise SystemExit(f"{len(integrity_errors)} source files failed integrity checks; run fetch --force or restore the catalogued files:\n" + "\n".join(integrity_errors[:20]))
    translator = Translator()
    registry = Registry(translator)
    temporary = config.DATA_DIR / "arm_customs_stats.building.duckdb"
    temporary.unlink(missing_ok=True)
    temporary.with_name(temporary.name + ".wal").unlink(missing_ok=True)
    con = duckdb.connect(str(temporary))
    con.execute("PRAGMA threads=4")
    try:
        con.execute((config.ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
        _load_reference(con)
        items, publications, file_to_item, file_to_lang = _metadata(con, registry)
        observations = []
        observation_id = 0
        item_by_id = {item["id"]: item for item in items}
        for index, record in enumerate(files, 1):
            path = raw_file_path(record)
            ext = record["ext"].lower()
            lang = file_to_lang[record["file_id"]]
            try:
                if ext in ("xls", "xlsx", "pdf"):
                    if ext == "pdf":
                        pages = read_document(path, ext, lang)
                        insert(con, "meta_document_text", [{"file_id": record["file_id"], "page_num": page, "text": text} for page, text in pages])
                        sheets = read_pdf_tables(path, lang)
                    else:
                        sheets = read_workbook(path, record["detected_format"], lang)
                    item = item_by_id[file_to_item[record["file_id"]]]
                    title_years = set(re.findall(r"(?:19|20)\d\d", item.get("title_hy") or ""))
                    default_year = next(iter(title_years)) if len(title_years) == 1 and item["type_id"] != 9 else None
                    if item["type_id"] == 4:
                        default_flow = "export"
                    elif item["type_id"] in (5, 7, 8, 101):
                        default_flow = "import"
                    elif item["type_id"] == 13:
                        title = (item.get("title_hy") or "").casefold()
                        is_export = "արտահանման" in title
                        is_import = "ներմուծման" in title
                        default_flow = "export" if is_export and not is_import else "import" if is_import and not is_export else None
                    else:
                        default_flow = None
                    parsed_observations, observation_id = _table_data(con, record, sheets, item["id"], registry, observation_id, default_year, default_flow)
                    observations.extend(parsed_observations)
                    record["parse_status"] = "parsed"
                elif ext == "docx":
                    pages = read_document(path, ext, lang)
                    insert(con, "meta_document_text", [{"file_id": record["file_id"], "page_num": page, "text": text} for page, text in pages])
                    record["parse_status"] = "text_extracted"
                else:
                    record["parse_status"] = "downloaded"
                record.pop("parse_error", None)
            except Exception as exc:  # noqa: BLE001
                record["parse_status"] = "error"
                record["parse_error"] = f"{type(exc).__name__}: {exc}"
                log.error("parse failed %s %s: %s", record["file_id"], path, exc)
            if index % 25 == 0:
                log.info("parsed %d/%d files; observations=%d", index, len(files), observation_id)
        insert(con, "observation", observations)
        _html(con, items, publications, registry)
        registry.finalize(con)
        insert(con, "meta_file", [{key: row.get(key) for key in ("file_id", "url", "source_path", "ext", "detected_format", "size_bytes", "sha256", "downloaded_at", "parse_status", "parse_error")} for row in files])
        con.execute((config.ROOT / "sql" / "views.sql").read_text(encoding="utf-8"))
        qc_path = config.ROOT / "sql" / "qc.sql"
        if qc_path.exists():
            con.execute(qc_path.read_text(encoding="utf-8"))
        errors = con.execute("SELECT count(*) FROM meta_file WHERE parse_status = 'error'").fetchone()[0]
        con.close()
        if errors:
            raise RuntimeError(f"database contains {errors} source parsing errors; inspect meta_file before publishing")
        temporary.replace(config.DUCKDB_PATH)
        log.info("built %s: %d observations", config.DUCKDB_PATH, observation_id)
        return config.DUCKDB_PATH
    except Exception:
        con.close()
        raise
