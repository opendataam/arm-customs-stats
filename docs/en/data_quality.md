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
| `html_unparsed_rows` | quarterly HTML rows with missing years or values, or invalid values; each failure has a reason in `qc_html_row` |
| `html_invalid_values` | missing, non-finite, negative or out-of-range values in typed HTML tables |
| `html_value_mismatches` | typed HTML values that do not match `raw_html_cell` at the same item and source row |
| `declaration_sum_errors` | declaration quarters without two methods or with shares that do not sum to 100% within rounding tolerance |
| `inferred_year_outside_publication` | inferred years that conflict with explicit title years and lack supporting source period cells |
| `identifier_observations` | source identifiers copied into numeric facts; a `FAIL` gate |
| `country_context_errors` | country-commodity columns contaminated by the first row-section country; a `FAIL` gate |
| `missing_year_attributes`, `missing_flow_attributes` | heuristic attributes that remain unknown, reported by section in `qc_attribute_coverage` |
| `hs_reference_gaps`, `hs_code_shape_warnings`, `hs_name_gaps` | absent, non-standard or unnamed codes, including documented source-specific exceptions |
| `bilingual_source_mismatches`, `bilingual_observation_mismatches` | ARM/RU differences in raw numeric content or normalized output |
| `monthly_source_gaps` | missing months in established complete-year monthly series |
| `granularity_outliers` | section 7 items whose observation count indicates declaration-level rather than aggregate granularity |

Detailed tables are `qc_untranslated_label`, `qc_pdf_without_tables`, `qc_duplicate_inspection_period`,
`qc_observation_without_context`, `qc_html_row` and the other quality-check tables above. The data dictionary reports
their current sizes. All HTML value and coverage checks are `FAIL` gates; the retained 2026 Q2 duplicate is a `WARN`.

```bash
make verify
```

```sql
SELECT * FROM qc_summary ORDER BY check_name;
SELECT * FROM meta_file WHERE parse_status = 'error';
SELECT * FROM qc_untranslated_label ORDER BY context_count DESC;
```

## Numeric parsing and inferred years

Typed quarterly HTML accepts `.`, `,` and the Armenian `․` decimal marks. Integer inspection counts additionally accept
valid comma- or space-grouped thousands, so `12,699` becomes 12699 rather than 12. Every quarterly source row is audited
in `qc_html_row`, including its raw values and failure reason; no incomplete row is silently discarded. `raw_html_cell`
retains the original text and independently parsed value.

In general table parsing, spaces are removed only from valid thousands groups. A composite string such as
`2222 6666 1111 5555` stays text rather than becoming one number. Text product codes such as `1901` are not interpreted
as years, and year-like substrings of longer codes are excluded. Identifiers, organization names and free-text product
descriptions are not used as row-period evidence. Genuine historical years in source headers are retained
even when the publication title names only later years. A single explicit title year is used only as a fallback. The
`year` field remains an auxiliary heuristic, not a substitute for reading the publication period.

## Semantic normalization and reference names

Merged-cell ranges are read from XLS, XLSX and Spreadsheet XML. Only actual header rows are propagated across columns;
a text-only first-column section remains a row parent instead of becoming a column label. Identifier columns are detected
both from headers and repeated code-shaped content, independently of whether Excel stores a code as text or a number.
Three-digit numeric legacy HS codes are padded to four digits. `unit_hint` is assigned only when a source unit can be
associated unambiguously with the observation; conflicting units produce `NULL`, not a synthetic multi-unit value.

Monthly notes use the same row-level audit as quarterly HTML. The source spelling `Դեկտեմեր` is explicitly mapped to
December, so the December 2025 note is retained. Unknown months or empty notes become `FAIL` rows in `qc_html_row`.

The current official EEC edition supplies Russian HS10 names. Historical codes absent from that edition are listed in
`data/reference/eec_tnved_manifest.json`. Since no official full English or Armenian HS10 list is available at the EEC
language URLs, `v_observation` uses exact names where available and otherwise inherits the parent HS4 name. The fields
`hs_name_hy_level`, `hs_name_ru_level` and `hs_name_en_level` make this fallback explicit; inherited names are not
presented as exact HS10 translations.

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
- PDF glyph deduplication requires matching text, font and size at nearly the same position; simple coordinate rounding
  is not used to remove distinct characters. Tables of different widths on one page are retained separately as
  `page_NNNN_table_N`; a single-width page remains `page_NNNN`. A prose PDF has no such rows and is listed in
  `qc_pdf_without_tables`.
- DOCX methodology is preserved as the original file and extracted text; it is not treated as a statistical fact table.
- Cached formula results are used where available. A formula and its cached value are both stored in the raw cell for
  XLSX; legacy XLS readers expose the calculated value but not all formula metadata.
- `year`, `flow`, `measure` and `hs_code` are heuristic attributes. `NULL` means not safely inferred, not missing source
  data. Full source semantics remain in the row and column contexts. In particular, codes in `type_id=7` identify the
  publication's internal list of selected social goods (for example, `0207` can denote rice); they are not validated HS
  codes and must not be joined to `dim_hs` merely because the digits match.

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


Confirmed source-coverage limitations include May 2020 missing from section 7, October–December 2024 missing from
section 8, and only total electric-vehicle counts (without the natural/legal-person split) for April–December 2025.
`qc_monthly_source_gap` reports the first two gaps. `qc_bilingual_comparison` distinguishes raw ARM/RU source differences
from normalization mismatches. `qc_granularity_outlier` flags the February 2025 declaration-level workbook in section 7
so it is not treated as comparable to the usual aggregate monthly tables.
