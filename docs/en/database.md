# DuckDB database

**English** | [Հայերեն](../hy/database.md) | [Русский](../ru/database.md)

The result is `data/arm_customs_stats.duckdb`. `make build` creates a new temporary database and replaces the finished
file atomically; it never appends a second copy of an updated source. The build uses only `data/catalog/`,
`data/reference/` and the local files in `data/raw/`.

The complete column list and row counts are in [data_dictionary.md](../data_dictionary.md), generated from the DuckDB
catalog. Descriptions are also stored in `COMMENT ON TABLE`, `COMMENT ON COLUMN` and `COMMENT ON VIEW`.

## Design

1. **Provenance first.** Every observation leads back to an item, document, worksheet or PDF page, cell and source URL.
2. **Lossless source layer.** All non-empty spreadsheet cells and all extracted PDF table cells are stored, including
   legacy text, formulas and Boolean values. Original downloaded files are retained separately.
3. **One generic fact model.** Publication layouts vary too much for a single wide trade table. `observation` stores one
   numeric measure cell; ordered row and column contexts retain the meaning of multi-row and merged headers.
4. **Useful typed attributes.** `year`, `flow`, `measure` and `hs_code` are filled when they can be inferred. They are
   `NULL` when ambiguous rather than guessed.
5. **Languages outside facts.** Atomic labels and composed contexts have `hy`, `ru` and `en` fields. Numeric facts do
   not depend on the language of a report.
6. **No unit conversion.** Values remain in source units. `unit_hint` and the headers contain thousand/million, AMD/USD,
   tonnes, pieces and percentages; check them before aggregation.
7. **Source anomalies remain.** Totals and detail rows, duplicate quarters, revisions and apparent source errors are not
   silently removed.

## Schema

```mermaid
erDiagram
    meta_language ||--o{ meta_page : lang
    meta_type ||--o{ meta_publication : type_id
    meta_publication ||--o{ meta_item : publication_id
    meta_item ||--o{ meta_item_file : item_id
    meta_file ||--o{ meta_item_file : file_id
    meta_file ||--o{ meta_sheet : file_id
    meta_file ||--o{ meta_document_text : file_id
    meta_item ||--o{ observation : item_id
    meta_file ||--o{ raw_table_cell : file_id
    meta_sheet ||--o{ observation : file_and_sheet
    dim_context ||--o{ dim_context_label : context_id
    dim_label ||--o{ dim_context_label : label_id
    dim_context ||--o{ observation : row_or_column_context
    dim_hs ||--o{ observation : hs_code
    meta_item ||--o{ raw_html_cell : item_id
    meta_item ||--o{ declaration_method_share : item_id
    meta_item ||--o{ inspection_stat : item_id
    meta_item ||--o{ trade_facilitation_note : item_id
```

### Metadata

| table | one row represents |
|---|---|
| `meta_language` | Armenian, Russian or English and the corresponding site prefix |
| `meta_page` | one downloaded language version of the section page |
| `meta_type` | one of the 15 thematic types, with official trilingual titles |
| `meta_publication` | a current or archive publication group and its source date |
| `meta_item` | a document or HTML item and its trilingual title |
| `meta_file` | a unique downloaded document, checksum and parsing status |
| `meta_item_file` | the item and language to which a file belongs |
| `meta_sheet` | an Excel worksheet or a PDF page containing extracted tables |
| `meta_document_text` | extracted text of one PDF page or DOCX document |

### Source and normalized data

| table | contents |
|---|---|
| `raw_table_cell` | every non-empty Excel or extracted PDF table cell; raw and Unicode text, number, Boolean, formula and label |
| `observation` | numeric measure cell with source coordinates, inferred year/flow/measure/HS code, value and unit hint |
| `dim_label` | atomic source text and its translations, with `translation_method` |
| `dim_context` | an ordered row or column header path in three languages |
| `dim_context_label` | labels comprising a context, in source order |
| `raw_html_cell` | source cells of HTML tables, including `rowspan` and `colspan` |
| `declaration_method_share` | self-declaration/customs-broker percentages by year and quarter |
| `inspection_stat` | inspection counts and shares by year and quarter |
| `trade_facilitation_note` | monthly reporting notes in three languages |

`observation.observation_id` is stable for a fixed ordered source snapshot. The natural alternative key is
`(file_id, sheet_index, row_num, col_num)`, which also joins directly to `raw_table_cell`.

### Reference tables

- `dim_country` — Armstat partner-country codes and Armenian/Russian/English names;
- `dim_country_alias` — alternative country spellings linked to those codes;
- `dim_hs` — 2-, 4- and 10-digit CN FEA codes, hierarchy and names;
- `dim_hs_section` — CN FEA sections I–XXI.

These are translation and lookup aids. A source label that differs from a reference spelling is still preserved.

### Views

| view | purpose |
|---|---|
| `v_observation` | main trilingual fact view with item metadata, flow names, HS names, contexts and source URL |
| `v_declaration_method_share` | declaration shares with method names in three languages |
| `v_inspection_stat` | inspection data with publication year |
| `v_sources` | all documents and HTML-only items, including metadata and URL |
| `v_label_translation_coverage` | total label counts and language coverage |

`v_observation` includes `file_lang` for distinguishing parallel ARM/RU editions. HS names come from the exact code when
available and otherwise from the parent HS4 position; inspect `hs_name_hy_level`, `hs_name_ru_level` and
`hs_name_en_level` before treating a name as an exact HS10 translation. The typed HTML views and `v_sources` expose
`source_url` for HTML-only items as well as files.

## Aggregation rules

**Do not sum all rows by year.** The same period may be reported in several editions, on multiple sheets and in detail
and total rows. Start with a selected `item_id` or publication, inspect `row_en` and `column_en`, and identify the unit.
The generic layer deliberately does not declare every number additive.

- `year` is a data year inferred from a header, not necessarily the publication year.
- `publication_year` identifies the website edition.
- `flow` can be `export`, `import`, `mutual` or `total`; `NULL` is preferable to a guess.
- `measure` can be `quantity`, `value`, `weight`, `share` or `importer_count`.
- `hs_code` is a string and joins to `dim_hs.hs_code`; a value in this field does not imply that every row context is a
  complete HS description.

## Example queries

Open the database with `duckdb data/arm_customs_stats.duckdb -readonly` or Python:

```python
import duckdb
con = duckdb.connect("data/arm_customs_stats.duckdb", read_only=True)
```

Find gold values for HS heading 7108 in export commodity-group publications (multiple editions are returned):

```sql
SELECT item_id, item_en, year, row_en, column_en,
       value_number, unit_hint, source_url
FROM v_observation
WHERE hs_code = '7108' AND year = 2025 AND type_id = 4
  AND measure = 'value' AND item_en ILIKE '%commodity group%'
ORDER BY item_id, row_num, col_num;
```

Inspect the declaration-method time series:

```sql
SELECT year, quarter, method_en, method_ru, method_hy, share_pct
FROM v_declaration_method_share
ORDER BY year, quarter, method_en;
```

Check repeated inspection quarters before using them:

```sql
SELECT * FROM qc_duplicate_inspection_period;

SELECT *
FROM v_inspection_stat
WHERE (year, quarter) IN (
    SELECT year, quarter FROM qc_duplicate_inspection_period
)
ORDER BY year, quarter, source_row;
```

Trace a number back to its source cell and labels:

```sql
SELECT c.text_raw, c.text_clean, c.value_number, c.formula,
       s.sheet_name, f.url
FROM observation o
JOIN raw_table_cell c USING (file_id, sheet_index, row_num, col_num)
JOIN meta_sheet s USING (file_id, sheet_index)
JOIN meta_file f USING (file_id)
WHERE o.observation_id = 1;
```

Audit translations:

```sql
SELECT * FROM v_label_translation_coverage;
SELECT * FROM qc_untranslated_label ORDER BY context_count DESC;
```

See [data_quality.md](data_quality.md) for checks and known limitations, and
[maintenance.md](maintenance.md) for updates.
