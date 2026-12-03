# Data quality

**English** | [Հայերեն](../hy/data_quality.md) | [Русский](../ru/data_quality.md)

The authoritative results for the current file are in `qc_summary`; run `make verify` after every build. `FAIL` blocks a
clean verification, while `WARN` identifies a source limitation or an anomaly that must be reviewed analytically.

## Checks

| check | meaning |
|---|---|
| `source_parse_errors` | documents that could not be read; all source files must otherwise remain represented in `meta_file` |
| `untranslated_context_labels` | labels used by observations with a missing Armenian, Russian or English value |
| `missing_item_title_translations` | non-empty Armenian document titles without a Russian or English title |
| `orphan_observations` | normalized values without their original source cell |
| `pdf_without_tables` | PDFs with text but no extracted ruled table; expected for methodological prose |
| `duplicate_inspection_periods` | repeated year/quarter rows in the HTML inspection table |
| `observations_without_context` | numeric cells for which neither row nor column labels could be inferred |

Detailed tables are `qc_untranslated_label`, `qc_pdf_without_tables`, `qc_duplicate_inspection_period` and
`qc_observation_without_context`. The data dictionary reports their current sizes.

```bash
make verify
```

```sql
SELECT * FROM qc_summary ORDER BY check_name;
SELECT * FROM meta_file WHERE parse_status = 'error';
SELECT * FROM qc_untranslated_label ORDER BY context_count DESC;
```

## Confirmed source anomaly

The 2026 HTML inspection publication contains **two rows labelled “2nd quarter”**. They report 2,213 and 2,373
inspection cases respectively; both show a 3.04% share. They are retained with different `source_row` values. The
pipeline does not guess which row is a correction or whether one belongs to another quarter.

```sql
SELECT * FROM v_inspection_stat
WHERE year = 2026 AND quarter = 2
ORDER BY source_row;
```

## Extraction limitations

- The generic observation model is deliberately conservative, but header inference can still be wrong for a new or
  irregular layout. `raw_table_cell` and the original file are authoritative. Inspect warnings before publishing totals.
- Some PDF cells contain several visual subrows or wrapped lines. Their values and composite labels are preserved, but
  a composite label may require manual disaggregation for fine-grained analysis.
- A PDF page is represented as a `meta_sheet` row named `page_NNNN`. A prose PDF has no such rows and is listed in
  `qc_pdf_without_tables`.
- DOCX methodology is preserved as the original file and extracted text; it is not treated as a statistical fact table.
- Cached formula results are used where available. A formula and its cached value are both stored in the raw cell for
  XLSX; legacy XLS readers expose the calculated value but not all formula metadata.
- `year`, `flow`, `measure` and `hs_code` are heuristic attributes. `NULL` means not safely inferred, not missing source
  data. Full source semantics remain in the row and column contexts.

## Revisions, totals and units

Publications are snapshots, not a single continuously revised database. The same year can occur in an annual file, a
half-year comparison, a country/product cross-table and later archive editions. Values can differ. No automatic “latest
value wins” rule is applied across unlike tables.

Total, section, country-group and detail rows coexist. Row context must be inspected before aggregation. Likewise,
`unit_hint` may contain thousand USD, million USD, million AMD, tonnes, thousand tonnes, pieces or percentages. Numeric
values are not converted. In particular, percentages may be stored as `6.32`, not `0.0632`.

## Text and translations

ARMSCII decoding and repeated-PDF-character repair are deterministic transformations of derived text. `text_raw` keeps
the original extracted string and the downloaded document remains unchanged. Rare glyph or spelling errors in the source
are documented rather than silently corrected in numeric data.

Translation coverage has two scopes:

- `qc_untranslated_label` is the strict gate for labels actually used in observation contexts;
- `v_label_translation_coverage` includes every raw label, including prose or unusual fragments that may not participate
  in an observation. Its `proper_name_labels`, `source_only_labels` and `untranslated_labels` columns separate actual
  translation coverage from source-form exceptions.

For readability, a proper name or declaration-specific description may be repeated unchanged in the three language
fields. This is **not counted as a translation**: its method is `proper name (source form)`,
`source description (not translated)`, `source fragment (not translated)` or `source error`. Generic translated HS names
remain available in `v_observation.hs_name_hy/ru/en` when the code is known.

Country/CN FEA reference names can be absent for a language or a highly specific code. Curated translations are reviewed
but are not official SRC translations. Methodological prose in PDF/DOCX is not fully translated; statistical row/column
labels, item titles and typed HTML tables are the trilingual scope.

## Current and future periods

The snapshot date is 3 December 2026. Different sections have different latest periods: some monthly document titles
reach October 2026, while HTML quarterly tables may end earlier. Do not interpret absence of later observations as zero.
The archive includes comparison years earlier than its publication-group year (for example 2001 values in a 2002 group).
