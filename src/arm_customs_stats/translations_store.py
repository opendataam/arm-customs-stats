from __future__ import annotations

from collections import defaultdict

import duckdb

from . import config
from .db import insert
from .translations import Translator
from .utils import read_json


def _classify_source_only_labels(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        UPDATE dim_label SET text_hy = coalesce(text_hy, text_ru, text_en),
                             text_ru = coalesce(text_hy, text_ru, text_en),
                             text_en = coalesce(text_hy, text_ru, text_en),
                             translation_method = 'proper name (source form)'
        WHERE translation_method = 'untranslated'
          AND regexp_matches(coalesce(text_hy, text_ru, text_en), '(?i)(ՍՊԸ|ՓԲԸ|ԲԲԸ|ԱՁ|Ա/Ձ|ՊՄԿ|LLC|LTD|ООО|ЗАО|ОАО|ИП)')
    """)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _micro_labels AS
        WITH micro_files AS (
            SELECT DISTINCT file_id FROM raw_table_cell WHERE text_clean = 'Կազմակերպության անունը'
        )
        SELECT DISTINCT c.label_id,
               CASE c.col_num WHEN 2 THEN 'proper name (source form)'
                              WHEN 4 THEN 'source description (not translated)'
                              ELSE 'source identifier (not translated)' END AS method
        FROM raw_table_cell c JOIN micro_files USING (file_id)
        WHERE c.col_num IN (1, 2, 3, 4) AND c.label_id IS NOT NULL
    """)
    con.execute("""
        UPDATE dim_label AS l SET text_hy = coalesce(l.text_hy, l.text_ru, l.text_en),
                                  text_ru = coalesce(l.text_hy, l.text_ru, l.text_en),
                                  text_en = coalesce(l.text_hy, l.text_ru, l.text_en),
                                  translation_method = m.method
        FROM _micro_labels m WHERE l.label_id = m.label_id AND l.translation_method = 'untranslated'
    """)
    con.execute("DROP TABLE _micro_labels")


def _apply_hs_context_translations(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _hs_label_translation_ru AS
        WITH candidates AS (
            SELECT l.label_id
            FROM dim_label l JOIN raw_table_cell c USING (label_id)
            WHERE l.source_lang = 'ru' AND length(l.text_ru) >= 3
              AND (l.text_hy IS NULL OR l.text_en IS NULL)
              AND l.translation_method IN ('untranslated', 'arm-ext-trade reference', 'arm-ext-trade normalized match')
            GROUP BY l.label_id HAVING min(c.col_num) = max(c.col_num) AND max(c.col_num) <= 3
        ), possible AS (
            SELECT c.label_id, h.name_hy, h.name_en
            FROM candidates c
            JOIN dim_context_label cl ON cl.label_id = c.label_id
            JOIN observation o ON o.row_context_id = cl.context_id
            JOIN dim_hs h ON h.hs_code = CASE WHEN length(o.hs_code) = 2 THEN o.hs_code ELSE left(o.hs_code, 4) END AND length(o.hs_code) >= 2
            WHERE h.name_hy IS NOT NULL AND h.name_en IS NOT NULL
        )
        SELECT label_id, any_value(name_hy) AS name_hy, any_value(name_en) AS name_en
        FROM possible GROUP BY label_id
        HAVING count(DISTINCT concat_ws('||', name_hy, name_en)) = 1
    """)
    con.execute("""
        UPDATE dim_label AS l SET text_hy = h.name_hy, text_en = h.name_en,
                                  translation_method = 'arm-ext-trade HS context'
        FROM _hs_label_translation_ru h WHERE l.label_id = h.label_id
    """)
    con.execute("DROP TABLE _hs_label_translation_ru")
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _hs_label_translation AS
        WITH candidates AS (
            SELECT l.label_id
            FROM dim_label l JOIN raw_table_cell c USING (label_id)
            WHERE l.source_lang = 'hy'
              AND (l.text_ru IS NULL OR l.text_en IS NULL)
              AND l.translation_method IN ('untranslated', 'arm-ext-trade reference', 'arm-ext-trade normalized match')
              AND length(l.text_hy) >= 8
              AND NOT regexp_matches(l.text_hy, '(?i)^([0-9]|հազ|կգ|տոննա|հատ|քմ|խմ|լիտր|զույգ)')
            GROUP BY l.label_id HAVING min(c.col_num) = max(c.col_num) AND max(c.col_num) <= 3
        ), possible AS (
            SELECT c.label_id, h.name_ru, h.name_en
            FROM candidates c
            JOIN dim_context_label cl ON cl.label_id = c.label_id
            JOIN observation o ON o.row_context_id = cl.context_id
            JOIN dim_hs h ON h.hs_code = CASE WHEN length(o.hs_code) = 2 THEN o.hs_code ELSE left(o.hs_code, 4) END AND length(o.hs_code) >= 2
            WHERE h.name_ru IS NOT NULL AND h.name_en IS NOT NULL
        )
        SELECT label_id, any_value(name_ru) AS name_ru, any_value(name_en) AS name_en
        FROM possible GROUP BY label_id
        HAVING count(DISTINCT concat_ws('||', name_ru, name_en)) = 1
    """)
    con.execute("""
        UPDATE dim_label AS l SET text_ru = h.name_ru, text_en = h.name_en,
                                  translation_method = 'arm-ext-trade HS context'
        FROM _hs_label_translation h WHERE l.label_id = h.label_id
    """)
    con.execute("DROP TABLE _hs_label_translation")


def _classify_residual_fragments(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""
        UPDATE dim_label SET text_hy = coalesce(text_hy, text_ru, text_en),
                             text_ru = coalesce(text_hy, text_ru, text_en),
                             text_en = coalesce(text_hy, text_ru, text_en),
                             translation_method = 'source error'
        WHERE translation_method = 'untranslated'
          AND (regexp_matches(coalesce(text_hy, text_ru, text_en), '^#(DIV/0!|VALUE!|REF!|N/A)$')
               OR regexp_matches(coalesce(text_hy, text_ru, text_en), '^[0-9]{1,3}թ[.․]?$')
               OR coalesce(text_hy, text_ru, text_en) = '3թ. 4թ.')
    """)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE _pdf_fragments AS
        SELECT DISTINCT l.label_id
        FROM dim_label l
        JOIN raw_table_cell c USING (label_id)
        JOIN meta_file f USING (file_id)
        JOIN dim_context_label cl ON cl.label_id = l.label_id
        JOIN observation o ON o.row_context_id = cl.context_id
        WHERE l.translation_method = 'untranslated' AND f.ext = 'pdf' AND o.hs_code IS NOT NULL
    """)
    con.execute("""
        UPDATE dim_label AS l SET text_hy = coalesce(l.text_hy, l.text_ru, l.text_en),
                                  text_ru = coalesce(l.text_hy, l.text_ru, l.text_en),
                                  text_en = coalesce(l.text_hy, l.text_ru, l.text_en),
                                  translation_method = 'source fragment (not translated)'
        FROM _pdf_fragments p WHERE l.label_id = p.label_id
    """)
    con.execute("DROP TABLE _pdf_fragments")


def apply_translations(con: duckdb.DuckDBPyConnection, translator: Translator) -> None:
    rows = con.execute("SELECT label_id, source_lang, text_hy, text_ru, text_en FROM dim_label").fetchall()
    updates = []
    for label_id, source_lang, hy, ru, en in rows:
        source = {"hy": hy, "ru": ru, "en": en}.get(source_lang)
        if source is None:
            continue
        new_hy, new_ru, new_en, method = translator.translate(source, source_lang)
        updates.append({"label_id": label_id, "text_hy": new_hy, "text_ru": new_ru, "text_en": new_en, "translation_method": method})
    con.execute("CREATE OR REPLACE TEMP TABLE _label_update (label_id VARCHAR, text_hy VARCHAR, text_ru VARCHAR, text_en VARCHAR, translation_method VARCHAR)")
    insert(con, "_label_update", updates)
    con.execute("""
        UPDATE dim_label AS l SET text_hy = u.text_hy, text_ru = u.text_ru, text_en = u.text_en,
                                  translation_method = u.translation_method
        FROM _label_update u WHERE l.label_id = u.label_id
    """)
    con.execute("DROP TABLE _label_update")
    _classify_source_only_labels(con)
    _apply_hs_context_translations(con)
    _classify_residual_fragments(con)
    labels = {label_id: (hy, ru, en) for label_id, hy, ru, en in con.execute("SELECT label_id, text_hy, text_ru, text_en FROM dim_label").fetchall()}
    links = con.execute("SELECT context_id, label_id FROM dim_context_label ORDER BY context_id, sequence").fetchall()
    by_context = defaultdict(list)
    for context_id, label_id in links:
        by_context[context_id].append(label_id)
    context_updates = []
    for context_id, label_ids in by_context.items():
        values = []
        for lang_index in range(3):
            translated = [labels[label_id][lang_index] for label_id in label_ids]
            values.append(" | ".join(translated) if all(translated) else None)
        context_updates.append({"text_hy": values[0], "text_ru": values[1], "text_en": values[2], "context_id": context_id})
    con.execute("CREATE OR REPLACE TEMP TABLE _context_update (context_id VARCHAR, text_hy VARCHAR, text_ru VARCHAR, text_en VARCHAR)")
    insert(con, "_context_update", context_updates)
    con.execute("""
        UPDATE dim_context AS c SET text_hy = u.text_hy, text_ru = u.text_ru, text_en = u.text_en
        FROM _context_update u WHERE c.context_id = u.context_id
    """)
    con.execute("DROP TABLE _context_update")


def refresh_items_and_notes(con: duckdb.DuckDBPyConnection, translator: Translator) -> None:
    items = read_json(config.CATALOG_DIR / "items.json", [])
    type_titles = {type_id: (hy, ru, en) for type_id, hy, ru, en in con.execute("SELECT type_id, title_hy, title_ru, title_en FROM meta_type").fetchall()}
    updates = []
    for row in items:
        title = row.get("title_hy")
        official_ru, official_en = row.get("title_ru"), row.get("title_en")
        if not title and row["type_id"] in (10, 11, 12):
            title, type_ru, type_en = type_titles[row["type_id"]]
            official_ru = official_ru or type_ru
            official_en = official_en or type_en
        if not title:
            continue
        _, translated_ru, translated_en, _ = translator.translate(title, "hy")
        updates.append((title, official_ru or translated_ru, official_en or translated_en, row["id"]))
    con.executemany("UPDATE meta_item SET title_hy = ?, title_ru = ?, title_en = ? WHERE item_id = ?", updates)
    notes = con.execute("SELECT item_id, month, note_hy FROM trade_facilitation_note").fetchall()
    note_updates = []
    for item_id, month, note_hy in notes:
        _, ru, en, _ = translator.translate(note_hy, "hy")
        note_updates.append((ru, en, item_id, month))
    con.executemany("UPDATE trade_facilitation_note SET note_ru = ?, note_en = ? WHERE item_id = ? AND month = ?", note_updates)


def refresh_qc(con: duckdb.DuckDBPyConnection) -> None:
    for table in (
        "qc_summary", "qc_granularity_outlier", "qc_monthly_source_gap", "qc_bilingual_comparison", "qc_hs_name_gap",
        "qc_hs_code_shape", "qc_hs_reference_gap", "qc_attribute_coverage", "qc_country_column_context", "qc_identifier_observation",
        "qc_observation_without_context", "qc_inferred_year_outside_publication", "qc_declaration_sum", "qc_html_invalid_value",
        "qc_html_value_mismatch", "qc_duplicate_inspection_period", "qc_pdf_without_tables", "qc_untranslated_label",
    ):
        con.execute(f"DROP TABLE IF EXISTS {table}")
    con.execute((config.ROOT / "sql" / "qc.sql").read_text(encoding="utf-8"))


def refresh_database_translations() -> None:
    if not config.DUCKDB_PATH.exists():
        raise SystemExit("database not built: run the build command first")
    con = duckdb.connect(str(config.DUCKDB_PATH))
    try:
        con.execute("BEGIN TRANSACTION")
        translator = Translator()
        apply_translations(con, translator)
        refresh_items_and_notes(con, translator)
        con.execute((config.ROOT / "sql" / "views.sql").read_text(encoding="utf-8"))
        refresh_qc(con)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    finally:
        con.close()
