import json
from pathlib import Path

import duckdb
import pytest

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "arm_customs_stats.duckdb"

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="built DuckDB is not available")


@pytest.fixture(scope="module")
def con():
    connection = duckdb.connect(str(DB_PATH), read_only=True)
    yield connection
    connection.close()


def test_country_commodity_columns_do_not_contain_first_section_country(con):
    count = con.execute("""
        SELECT count(*) FROM v_observation v
        JOIN dim_country c ON c.name_en = split_part(v.column_en, ' | ', 3)
        WHERE v.item_en ILIKE '%country and commodity%'
    """).fetchone()[0]
    assert count == 0


def test_first_country_is_preserved_in_row_context(con):
    rows = con.execute("""
        SELECT row_num, row_en, column_en FROM v_observation
        WHERE item_id = 973 AND row_num IN (9, 10) ORDER BY row_num, col_num
    """).fetchall()
    assert rows
    assert all("Albania" in row[1] for row in rows)
    assert all("Albania" not in row[2] for row in rows)


def test_text_identifiers_are_not_observations(con):
    assert con.execute("SELECT count(*) FROM observation WHERE item_id = 53 AND col_num = 1").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM observation WHERE item_id = 370 AND col_num = 1").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM observation WHERE item_id = 175 AND row_num = 23 AND col_num = 1").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM observation WHERE item_id = 469 AND row_num = 8 AND col_num = 2").fetchone()[0] == 0
    assert con.execute("""
        SELECT count(*) FROM observation o
        JOIN meta_item i USING (item_id)
        LEFT JOIN dim_context rc ON rc.context_id = o.row_context_id
        WHERE i.type_id = 7 AND o.item_id != 837 AND o.col_num <= 3 AND o.hs_code IS NULL
          AND regexp_extract(rc.text_en, '(?:^|\\| )([0-9]{2,10})(?: \\| |$)', 1) != ''
          AND o.value_number = CAST(regexp_extract(rc.text_en, '(?:^|\\| )([0-9]{2,10})(?: \\| |$)', 1) AS DOUBLE)
    """).fetchone()[0] == 0


def test_bilingual_370_has_no_parser_generated_values(con):
    rows = con.execute("""
        SELECT l.lang, count(o.observation_id), round(sum(o.value_number), 4)
        FROM meta_item_file l JOIN observation o USING (file_id)
        WHERE l.item_id = 370 GROUP BY l.lang ORDER BY l.lang
    """).fetchall()
    assert len(rows) == 2
    assert rows[0][1:] == rows[1][1:]


def test_sheet_years_and_flows_are_recovered(con):
    expected = {472: 2023, 498: 2024, 862: 2024, 969: 2026}
    for item_id, year in expected.items():
        assert con.execute("SELECT DISTINCT year FROM observation WHERE item_id = ?", [item_id]).fetchall() == [(year,)]
    assert con.execute("SELECT count(*) FROM observation WHERE item_id = 53 AND year IS NULL").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM observation WHERE item_id IN (472, 473) AND flow IS NULL").fetchone()[0] == 0


def test_quantity_is_not_value_and_piece_units_are_present(con):
    assert con.execute("SELECT DISTINCT measure FROM observation WHERE item_id = 202 AND col_num = 4").fetchall() == [("weight",)]
    assert con.execute("SELECT count(*) FROM observation o JOIN meta_item i USING (item_id) WHERE i.type_id = 8 AND (o.measure IS NULL OR o.unit_hint IS NULL)").fetchone()[0] == 0


def test_december_2025_note_exists(con):
    row = con.execute("SELECT year, month FROM trade_facilitation_note WHERE item_id = 838 AND month = 12").fetchone()
    assert row == (2025, 12)


def test_hs_codes_are_padded_and_names_are_available(con):
    assert con.execute("SELECT count(*) FROM observation WHERE length(hs_code) = 3").fetchone()[0] == 0
    manifest = json.loads((DB_PATH.parent / "reference" / "eec_tnved_manifest.json").read_text())
    assert con.execute("SELECT count(*) FROM dim_hs WHERE level = 10 AND name_ru IS NOT NULL").fetchone()[0] == manifest["counts"]["hs10_russian_names"]
    assert con.execute("SELECT count(*) FROM dim_hs WHERE level = 10 AND name_ru IS NULL").fetchone()[0] == manifest["counts"]["existing_hs10_without_current_official_name"]
    assert con.execute("""
        SELECT count(*) FROM v_observation
        WHERE hs_code IS NOT NULL AND hs_code NOT IN ('0000', '7700')
          AND (hs_name_en IS NULL OR hs_name_hy IS NULL OR hs_name_ru IS NULL)
    """).fetchone()[0] == 0


def test_html_titles_and_source_urls_exist(con):
    assert con.execute("SELECT count(*) FROM meta_item WHERE type_id IN (10, 11, 12) AND (title_hy IS NULL OR title_ru IS NULL OR title_en IS NULL)").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM v_sources WHERE type_id IN (10, 11, 12) AND url IS NULL").fetchone()[0] == 0
    assert con.execute("SELECT count(*) FROM v_declaration_method_share WHERE source_url IS NULL").fetchone()[0] == 0


def test_hs_name_levels_distinguish_parent_fallback(con):
    row = con.execute("SELECT hs_name_ru_level, hs_name_en_level, hs_name_hy_level FROM v_observation WHERE hs_code = '2402100000' LIMIT 1").fetchone()
    assert row == (10, 4, 4)


def test_expected_source_gaps_and_outliers(con):
    assert con.execute("SELECT type_id, publication_year, month_num FROM qc_monthly_source_gap ORDER BY ALL").fetchall() == [
        (7, 2020, 5), (8, 2024, 10), (8, 2024, 11), (8, 2024, 12),
    ]
    assert con.execute("SELECT item_id FROM qc_granularity_outlier").fetchall() == [(837,)]


def test_bilingual_370_is_marked_consistent(con):
    row = con.execute("SELECT source_matches, observations_match FROM qc_bilingual_comparison WHERE item_id = 370").fetchone()
    assert row == (True, True)


def test_file_lang_is_available(con):
    assert set(con.execute("SELECT DISTINCT file_lang FROM v_observation WHERE item_id = 370").fetchall()) == {("hy",), ("ru",)}
