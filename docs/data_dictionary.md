# Data dictionary

Generated from the DuckDB catalog by `make docs`; do not edit by hand.

## `declaration_method_share`

table; **64 rows**.

HTML section 10: percentage of declarations submitted by self-declaration and through a customs broker.

| column | type | description |
|---|---|---|
| `item_id` | INTEGER |  |
| `source_row` | INTEGER |  |
| `year` | INTEGER |  |
| `quarter` | INTEGER |  |
| `method` | VARCHAR |  |
| `share_pct` | DOUBLE |  |

## `dim_context`

table; **188,193 rows**.

Ordered combination of labels describing the row or column of an observation.

| column | type | description |
|---|---|---|
| `context_id` | VARCHAR |  |
| `text_hy` | VARCHAR |  |
| `text_ru` | VARCHAR |  |
| `text_en` | VARCHAR |  |

## `dim_context_label`

table; **784,645 rows**.

Atomic labels making up each row or column context.

| column | type | description |
|---|---|---|
| `context_id` | VARCHAR |  |
| `sequence` | INTEGER |  |
| `label_id` | VARCHAR |  |

## `dim_country`

table; **254 rows**.

Trilingual partner-country reference exported from arm-ext-trade (Armstat source).

| column | type | description |
|---|---|---|
| `country_code` | INTEGER |  |
| `iso_alpha2` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `is_special` | BOOLEAN |  |

## `dim_country_alias`

table; **3,669 rows**.

All country-name spellings collected by arm-ext-trade, used to resolve aliases to dim_country.

| column | type | description |
|---|---|---|
| `country_code` | INTEGER |  |
| `lang` | VARCHAR |  |
| `name` | VARCHAR |  |
| `source` | VARCHAR |  |

## `dim_hs`

table; **12,526 rows**.

Trilingual 2-, 4- and 10-digit CN FEA reference exported from arm-ext-trade; codes are zero-padded strings.

| column | type | description |
|---|---|---|
| `hs_code` | VARCHAR |  |
| `level` | INTEGER |  |
| `parent_code` | VARCHAR |  |
| `section` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

## `dim_hs_section`

table; **21 rows**.

Sections I-XXI of the CN FEA in three languages.

| column | type | description |
|---|---|---|
| `section` | VARCHAR |  |
| `section_no` | INTEGER |  |
| `name_en` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_ru` | VARCHAR |  |

## `dim_label`

table; **84,296 rows**.

Unique source labels with curated or reference-based Armenian, Russian and English names.

| column | type | description |
|---|---|---|
| `label_id` | VARCHAR |  |
| `text_hy` | VARCHAR |  |
| `text_ru` | VARCHAR |  |
| `text_en` | VARCHAR |  |
| `source_lang` | VARCHAR |  |
| `translation_method` | VARCHAR |  |

## `inspection_stat`

table; **34 rows**.

HTML section 11: product inspection cases and their share of all cases. Duplicate source rows are retained with distinct source_row keys.

| column | type | description |
|---|---|---|
| `item_id` | INTEGER |  |
| `source_row` | INTEGER |  |
| `year` | INTEGER |  |
| `quarter` | INTEGER |  |
| `inspection_cases` | INTEGER |  |
| `share_pct` | DOUBLE |  |

## `meta_document_text`

table; **616 rows**.

Text extracted from PDF and DOCX methodological documents; the original files remain authoritative.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `page_num` | INTEGER |  |
| `text` | VARCHAR |  |

## `meta_file`

table; **798 rows**.

A unique downloadable source document, with its checksum and parsing status.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `url` | VARCHAR |  |
| `source_path` | VARCHAR |  |
| `ext` | VARCHAR |  |
| `detected_format` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `downloaded_at` | VARCHAR |  |
| `parse_status` | VARCHAR |  |
| `parse_error` | VARCHAR |  |

## `meta_item`

table; **809 rows**.

An individual source item: a downloadable document or an HTML table. Missing title translations are filled by the curated translation pipeline where possible.

| column | type | description |
|---|---|---|
| `item_id` | INTEGER |  |
| `publication_id` | INTEGER |  |
| `type_id` | INTEGER |  |
| `title_hy` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `desc_hy` | VARCHAR |  |
| `desc_ru` | VARCHAR |  |
| `desc_en` | VARCHAR |  |
| `created_at` | VARCHAR |  |
| `updated_at` | VARCHAR |  |

## `meta_item_file`

table; **798 rows**.

Links an item to its Armenian, Russian or English file. Most source items have only an Armenian file.

| column | type | description |
|---|---|---|
| `item_id` | INTEGER |  |
| `lang` | VARCHAR |  |
| `file_id` | VARCHAR |  |

## `meta_language`

table; **3 rows**.

Languages of the source website and of this publication.

| column | type | description |
|---|---|---|
| `lang` | VARCHAR |  |
| `site_code` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_native` | VARCHAR |  |

## `meta_page`

table; **3 rows**.

HTML of the customs statistics page in Armenian, Russian and English.

| column | type | description |
|---|---|---|
| `lang` | VARCHAR |  |
| `url` | VARCHAR |  |
| `fetched_at` | VARCHAR |  |
| `sha256` | VARCHAR |  |
| `raw_file` | VARCHAR |  |

## `meta_publication`

table; **112 rows**.

A current or archive publication group on the source website. date_label is the source date field; year is its four-digit value when available.

| column | type | description |
|---|---|---|
| `publication_id` | INTEGER |  |
| `type_id` | INTEGER |  |
| `department_id` | INTEGER |  |
| `date_label` | VARCHAR |  |
| `year` | INTEGER |  |
| `is_archive` | BOOLEAN |  |
| `created_at` | VARCHAR |  |
| `updated_at` | VARCHAR |  |

## `meta_sheet`

table; **1,799 rows**.

Every worksheet of every successfully parsed Excel workbook.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `sheet_name` | VARCHAR |  |
| `state` | VARCHAR |  |
| `n_rows` | INTEGER |  |
| `n_cols` | INTEGER |  |
| `n_cells` | INTEGER |  |
| `n_numeric_cells` | INTEGER |  |
| `n_observations` | INTEGER |  |

## `meta_type`

table; **15 rows**.

Fifteen thematic sections of the source page; titles are supplied by the website in all three languages.

| column | type | description |
|---|---|---|
| `type_id` | INTEGER |  |
| `sequence` | INTEGER |  |
| `title_hy` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `title_en` | VARCHAR |  |

## `observation`

table; **3,588,979 rows**.

Numeric measure cells from all parsed workbooks and PDF tables, excluding detected identifiers and period headers. year, flow, measure and hs_code are populated when safely inferred; contexts preserve the full source semantics.

| column | type | description |
|---|---|---|
| `observation_id` | BIGINT |  |
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `item_id` | INTEGER |  |
| `year` | INTEGER |  |
| `flow` | VARCHAR | export \| import \| mutual \| total; inferred from Armenian row/column labels. |
| `measure` | VARCHAR | quantity \| value \| weight \| share \| importer_count; NULL when the source meaning is ambiguous. |
| `hs_code` | VARCHAR | Zero-padded CN FEA code detected in an identifier column of the same row. |
| `row_context_id` | VARCHAR |  |
| `column_context_id` | VARCHAR |  |
| `value_number` | DOUBLE |  |
| `unit_hint` | VARCHAR |  |

## `qc_duplicate_inspection_period`

table; **1 rows**.

Repeated year/quarter rows in the source HTML; source_row distinguishes the retained records.

| column | type | description |
|---|---|---|
| `item_id` | INTEGER |  |
| `year` | INTEGER |  |
| `quarter` | INTEGER |  |
| `n_rows` | BIGINT |  |
| `source_rows` | VARCHAR |  |

## `qc_observation_without_context`

table; **0 rows**.

Observations for which neither a row nor a column label could be inferred; values remain available through raw_table_cell.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `n_observations` | BIGINT |  |

## `qc_pdf_without_tables`

table; **2 rows**.

PDF documents for which no table was extracted; methodological prose PDFs are expected here.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `url` | VARCHAR |  |
| `size_bytes` | BIGINT |  |

## `qc_summary`

table; **7 rows**.

Build quality gates. FAIL requires correction; WARN describes a source limitation or a known source anomaly.

| column | type | description |
|---|---|---|
| `check_name` | VARCHAR |  |
| `n_issues` | HUGEINT |  |
| `status` | VARCHAR |  |

## `qc_untranslated_label`

table; **0 rows**.

Labels used in observation contexts that lack at least one of the three language versions.

| column | type | description |
|---|---|---|
| `label_id` | VARCHAR |  |
| `source_text` | VARCHAR |  |
| `source_lang` | VARCHAR |  |
| `translation_method` | VARCHAR |  |
| `context_count` | BIGINT |  |

## `raw_html_cell`

table; **422 rows**.

Cells of tables embedded in the source website, including rowspan and colspan.

| column | type | description |
|---|---|---|
| `item_id` | INTEGER |  |
| `table_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `rowspan` | INTEGER |  |
| `colspan` | INTEGER |  |
| `text_hy` | VARCHAR |  |
| `value_number` | DOUBLE |  |
| `label_id` | VARCHAR |  |

## `raw_table_cell`

table; **6,980,123 rows**.

Lossless value-level copy of every non-empty Excel or extracted PDF table cell. text_raw preserves legacy ARMSCII text; text_clean is normalized Unicode.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `sheet_index` | INTEGER |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `text_raw` | VARCHAR |  |
| `text_clean` | VARCHAR |  |
| `value_number` | DOUBLE |  |
| `value_bool` | BOOLEAN |  |
| `cell_type` | VARCHAR |  |
| `formula` | VARCHAR |  |
| `label_id` | VARCHAR |  |

## `trade_facilitation_note`

table; **69 rows**.

HTML section 12: monthly notes explaining whether the averaged trade-facilitation indicators were reported.

| column | type | description |
|---|---|---|
| `item_id` | INTEGER |  |
| `year` | INTEGER |  |
| `month` | INTEGER |  |
| `note_hy` | VARCHAR |  |
| `note_ru` | VARCHAR |  |
| `note_en` | VARCHAR |  |

## `v_declaration_method_share`

view; **64 rows**.

Declaration-method percentages with method names in Armenian, Russian and English.

| column | type | description |
|---|---|---|
| `item_id` | INTEGER |  |
| `source_row` | INTEGER |  |
| `year` | INTEGER |  |
| `quarter` | INTEGER |  |
| `method` | VARCHAR |  |
| `share_pct` | DOUBLE |  |
| `publication_year` | INTEGER |  |
| `method_hy` | VARCHAR |  |
| `method_ru` | VARCHAR |  |
| `method_en` | VARCHAR |  |

## `v_inspection_stat`

view; **34 rows**.

Inspection counts and shares; publication_year identifies the website edition.

| column | type | description |
|---|---|---|
| `item_id` | INTEGER |  |
| `source_row` | INTEGER |  |
| `year` | INTEGER |  |
| `quarter` | INTEGER |  |
| `inspection_cases` | INTEGER |  |
| `share_pct` | DOUBLE |  |
| `publication_year` | INTEGER |  |

## `v_label_translation_coverage`

view; **1 rows**.

Number and percentage of atomic source labels translated into each language.

| column | type | description |
|---|---|---|
| `labels` | BIGINT |  |
| `hy` | BIGINT |  |
| `ru` | BIGINT |  |
| `en` | BIGINT |  |
| `ru_pct` | DOUBLE |  |
| `en_pct` | DOUBLE |  |
| `proper_name_labels` | BIGINT |  |
| `source_only_labels` | BIGINT |  |
| `untranslated_labels` | BIGINT |  |

## `v_observation`

view; **3,588,979 rows**.

Main trilingual view of every numeric workbook observation with its source and row/column context.

| column | type | description |
|---|---|---|
| `observation_id` | BIGINT |  |
| `type_id` | INTEGER |  |
| `type_hy` | VARCHAR |  |
| `type_ru` | VARCHAR |  |
| `type_en` | VARCHAR |  |
| `item_id` | INTEGER |  |
| `item_hy` | VARCHAR |  |
| `item_ru` | VARCHAR |  |
| `item_en` | VARCHAR |  |
| `publication_year` | INTEGER |  |
| `file_id` | VARCHAR |  |
| `year` | INTEGER |  |
| `flow` | VARCHAR |  |
| `flow_hy` | VARCHAR |  |
| `flow_ru` | VARCHAR |  |
| `flow_en` | VARCHAR |  |
| `measure` | VARCHAR |  |
| `hs_code` | VARCHAR |  |
| `hs_name_hy` | VARCHAR |  |
| `hs_name_ru` | VARCHAR |  |
| `hs_name_en` | VARCHAR |  |
| `sheet_name` | VARCHAR |  |
| `row_num` | INTEGER |  |
| `col_num` | INTEGER |  |
| `row_hy` | VARCHAR |  |
| `row_ru` | VARCHAR |  |
| `row_en` | VARCHAR |  |
| `column_hy` | VARCHAR |  |
| `column_ru` | VARCHAR |  |
| `column_en` | VARCHAR |  |
| `value_number` | DOUBLE |  |
| `unit_hint` | VARCHAR |  |
| `source_url` | VARCHAR |  |

## `v_sources`

view; **822 rows**.

Trilingual inventory of all downloadable documents and HTML-only items.

| column | type | description |
|---|---|---|
| `type_id` | INTEGER |  |
| `type_hy` | VARCHAR |  |
| `type_ru` | VARCHAR |  |
| `type_en` | VARCHAR |  |
| `publication_id` | INTEGER |  |
| `year` | INTEGER |  |
| `is_archive` | BOOLEAN |  |
| `item_id` | INTEGER |  |
| `item_hy` | VARCHAR |  |
| `item_ru` | VARCHAR |  |
| `item_en` | VARCHAR |  |
| `file_lang` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `ext` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `parse_status` | VARCHAR |  |
| `url` | VARCHAR |  |
