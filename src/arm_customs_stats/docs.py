from __future__ import annotations

import logging

import duckdb

from . import config

log = logging.getLogger(__name__)

TEXT = {
    "en": {"title": "Source inventory", "generated": "Generated from the built DuckDB database by `make docs`; do not edit by hand.", "type": "Type", "items": "Items", "files": "Files", "years": "Publication years", "inventory": "Documents and HTML items", "cols": ["type", "year", "item", "language", "format", "status", "title", "source"]},
    "hy": {"title": "Աղբյուրների ցանկ", "generated": "Ավտոմատ ստեղծվում է DuckDB բազայից `make docs` հրամանով․ մի խմբագրեք ձեռքով։", "type": "Տեսակ", "items": "Տարրեր", "files": "Ֆայլեր", "years": "Հրապարակման տարիներ", "inventory": "Փաստաթղթեր և HTML տարրեր", "cols": ["տեսակ", "տարի", "տարր", "լեզու", "ձևաչափ", "վիճակ", "անվանում", "աղբյուր"]},
    "ru": {"title": "Перечень источников", "generated": "Создаётся автоматически из DuckDB командой `make docs`; не редактировать вручную.", "type": "Раздел", "items": "Публикации", "files": "Файлы", "years": "Годы публикаций", "inventory": "Документы и HTML-элементы", "cols": ["раздел", "год", "публикация", "язык", "формат", "статус", "название", "источник"]},
}


def md(value) -> str:
    return "" if value is None else str(value).replace("\r", " ").replace("|", "\\|").replace("\n", " ")


def row(values) -> str:
    return "| " + " | ".join(md(value) for value in values) + " |"


def write_inventory(con, docs_dir) -> None:
    summary = con.execute("SELECT type_id, any_value(type_hy), any_value(type_ru), any_value(type_en), count(DISTINCT item_id), count(file_id), min(year), max(year) FROM v_sources GROUP BY type_id ORDER BY type_id").fetchall()
    files = con.execute("SELECT type_id, type_hy, type_ru, type_en, year, item_id, file_lang, ext, parse_status, item_hy, item_ru, item_en, url FROM v_sources ORDER BY type_id, year, item_id").fetchall()
    for lang, text in TEXT.items():
        title_index = {"hy": 1, "ru": 2, "en": 3}[lang]
        lines = [f"# {text['title']}", "", text["generated"], "", "| type_id | " + text["type"] + " | " + text["items"] + " | " + text["files"] + " | " + text["years"] + " |", "|---|---|---|---|---|"]
        for record in summary:
            years = str(record[6]) if record[6] == record[7] else f"{record[6]}–{record[7]}"
            lines.append(row([record[0], record[title_index], record[4], record[5], years]))
        lines += ["", "## " + text["inventory"], "", row(["type_id", *text["cols"]]), "|" + "---|" * (len(text["cols"]) + 1)]
        for record in files:
            item_title = record[{"hy": 9, "ru": 10, "en": 11}[lang]] or record[9]
            values = [record[0], record[{"hy": 1, "ru": 2, "en": 3}[lang]], record[4], record[5], record[6] or "html", record[7] or "html", record[8] or "parsed", item_title, f"[src.am]({record[12]})" if record[12] else ""]
            lines.append(row(values))
        path = docs_dir / lang / "inventory.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def write_dictionary(con, path) -> None:
    objects = con.execute("SELECT table_name, 'table', comment FROM duckdb_tables() WHERE schema_name = 'main' UNION ALL SELECT view_name, 'view', comment FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal ORDER BY 1").fetchall()
    columns = con.execute("SELECT table_name, column_name, data_type, comment FROM duckdb_columns() WHERE schema_name = 'main' ORDER BY table_name, column_index").fetchall()
    by_table = {}
    for table, name, data_type, comment in columns:
        by_table.setdefault(table, []).append((name, data_type, comment))
    lines = ["# Data dictionary", "", "Generated from the DuckDB catalog by `make docs`; do not edit by hand.", ""]
    for name, kind, comment in objects:
        count = con.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
        lines += [f"## `{name}`", "", f"{kind}; **{count:,} rows**.", "", md(comment) or "No description.", "", "| column | type | description |", "|---|---|---|"]
        for column, data_type, description in by_table.get(name, []):
            lines.append(row([f"`{column}`", data_type, description]))
        lines.append("")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def generate() -> None:
    if not config.DUCKDB_PATH.exists():
        raise SystemExit("database not built: run the build command first")
    con = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    try:
        config.DOCS_DIR.mkdir(parents=True, exist_ok=True)
        write_inventory(con, config.DOCS_DIR)
        write_dictionary(con, config.DOCS_DIR / "data_dictionary.md")
    finally:
        con.close()
    log.info("documentation generated in %s", config.DOCS_DIR)
