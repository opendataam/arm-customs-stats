CREATE TABLE meta_language (
    lang VARCHAR PRIMARY KEY,
    site_code VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_native VARCHAR NOT NULL
);
COMMENT ON TABLE meta_language IS 'Languages of the source website and of this publication.';

CREATE TABLE meta_page (
    lang VARCHAR PRIMARY KEY,
    url VARCHAR NOT NULL,
    fetched_at VARCHAR NOT NULL,
    sha256 VARCHAR NOT NULL,
    raw_file VARCHAR NOT NULL
);
COMMENT ON TABLE meta_page IS 'HTML of the customs statistics page in Armenian, Russian and English.';

CREATE TABLE meta_type (
    type_id INTEGER PRIMARY KEY,
    sequence INTEGER,
    title_hy VARCHAR,
    title_ru VARCHAR,
    title_en VARCHAR
);
COMMENT ON TABLE meta_type IS 'Fifteen thematic sections of the source page; titles are supplied by the website in all three languages.';

CREATE TABLE meta_publication (
    publication_id INTEGER PRIMARY KEY,
    type_id INTEGER NOT NULL,
    department_id INTEGER,
    date_label VARCHAR,
    year INTEGER,
    is_archive BOOLEAN,
    created_at VARCHAR,
    updated_at VARCHAR
);
COMMENT ON TABLE meta_publication IS 'A current or archive publication group on the source website. date_label is the source date field; year is its four-digit value when available.';

CREATE TABLE meta_item (
    item_id INTEGER PRIMARY KEY,
    publication_id INTEGER NOT NULL,
    type_id INTEGER NOT NULL,
    title_hy VARCHAR,
    title_ru VARCHAR,
    title_en VARCHAR,
    desc_hy VARCHAR,
    desc_ru VARCHAR,
    desc_en VARCHAR,
    created_at VARCHAR,
    updated_at VARCHAR
);
COMMENT ON TABLE meta_item IS 'An individual source item: a downloadable document or an HTML table. Missing title translations are filled by the curated translation pipeline where possible.';

CREATE TABLE meta_file (
    file_id VARCHAR PRIMARY KEY,
    url VARCHAR NOT NULL,
    source_path VARCHAR NOT NULL,
    ext VARCHAR NOT NULL,
    detected_format VARCHAR,
    size_bytes BIGINT,
    sha256 VARCHAR,
    downloaded_at VARCHAR,
    parse_status VARCHAR,
    parse_error VARCHAR
);
COMMENT ON TABLE meta_file IS 'A unique downloadable source document, with its checksum and parsing status.';

CREATE TABLE meta_item_file (
    item_id INTEGER NOT NULL,
    lang VARCHAR NOT NULL,
    file_id VARCHAR NOT NULL,
    PRIMARY KEY (item_id, lang, file_id)
);
COMMENT ON TABLE meta_item_file IS 'Links an item to its Armenian, Russian or English file. Most source items have only an Armenian file.';

CREATE TABLE meta_sheet (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    sheet_name VARCHAR NOT NULL,
    state VARCHAR,
    n_rows INTEGER,
    n_cols INTEGER,
    n_cells INTEGER,
    n_numeric_cells INTEGER,
    n_observations INTEGER,
    PRIMARY KEY (file_id, sheet_index)
);
COMMENT ON TABLE meta_sheet IS 'Every worksheet of every successfully parsed Excel workbook or extracted PDF table page, including merged-cell ranges used for header inference.';

CREATE TABLE meta_document_text (
    file_id VARCHAR NOT NULL,
    page_num INTEGER,
    text VARCHAR,
    PRIMARY KEY (file_id, page_num)
);
COMMENT ON TABLE meta_document_text IS 'Text extracted from PDF and DOCX methodological documents; the original files remain authoritative.';

CREATE TABLE dim_label (
    label_id VARCHAR PRIMARY KEY,
    text_hy VARCHAR,
    text_ru VARCHAR,
    text_en VARCHAR,
    source_lang VARCHAR,
    translation_method VARCHAR
);
COMMENT ON TABLE dim_label IS 'Unique source labels with curated or reference-based Armenian, Russian and English names.';

CREATE TABLE dim_context (
    context_id VARCHAR PRIMARY KEY,
    text_hy VARCHAR,
    text_ru VARCHAR,
    text_en VARCHAR
);
COMMENT ON TABLE dim_context IS 'Ordered combination of labels describing the row or column of an observation.';

CREATE TABLE dim_context_label (
    context_id VARCHAR NOT NULL,
    sequence INTEGER NOT NULL,
    label_id VARCHAR NOT NULL,
    PRIMARY KEY (context_id, sequence, label_id)
);
COMMENT ON TABLE dim_context_label IS 'Atomic labels making up each row or column context.';

CREATE TABLE dim_country (
    country_code INTEGER PRIMARY KEY,
    iso_alpha2 VARCHAR,
    name_en VARCHAR,
    name_hy VARCHAR,
    name_ru VARCHAR,
    is_special BOOLEAN
);
COMMENT ON TABLE dim_country IS 'Trilingual partner-country reference exported from arm-ext-trade (Armstat source).';

CREATE TABLE dim_country_alias (
    country_code INTEGER NOT NULL,
    lang VARCHAR NOT NULL,
    name VARCHAR NOT NULL,
    source VARCHAR
);
COMMENT ON TABLE dim_country_alias IS 'All country-name spellings collected by arm-ext-trade, used to resolve aliases to dim_country.';

CREATE TABLE dim_hs (
    hs_code VARCHAR PRIMARY KEY,
    level INTEGER,
    parent_code VARCHAR,
    section VARCHAR,
    name_en VARCHAR,
    name_hy VARCHAR,
    name_ru VARCHAR
);
COMMENT ON TABLE dim_hs IS 'Trilingual 2-, 4- and 10-digit CN FEA reference exported from arm-ext-trade; codes are zero-padded strings.';

CREATE TABLE dim_hs_section (
    section VARCHAR PRIMARY KEY,
    section_no INTEGER,
    name_en VARCHAR,
    name_hy VARCHAR,
    name_ru VARCHAR
);
COMMENT ON TABLE dim_hs_section IS 'Sections I-XXI of the CN FEA in three languages.';

CREATE TABLE raw_table_cell (
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    text_raw VARCHAR,
    text_clean VARCHAR,
    value_number DOUBLE,
    value_bool BOOLEAN,
    cell_type VARCHAR,
    formula VARCHAR,
    label_id VARCHAR,
    PRIMARY KEY (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE raw_table_cell IS 'Lossless value-level copy of every non-empty Excel or extracted PDF table cell. text_raw preserves legacy ARMSCII text; text_clean is normalized Unicode.';

CREATE TABLE raw_html_cell (
    item_id INTEGER NOT NULL,
    table_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    rowspan INTEGER,
    colspan INTEGER,
    text_hy VARCHAR,
    value_number DOUBLE,
    label_id VARCHAR,
    PRIMARY KEY (item_id, table_index, row_num, col_num)
);
COMMENT ON TABLE raw_html_cell IS 'Cells of tables embedded in the source website, including rowspan and colspan.';

CREATE TABLE observation (
    observation_id BIGINT PRIMARY KEY,
    file_id VARCHAR NOT NULL,
    sheet_index INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    col_num INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    year INTEGER,
    flow VARCHAR,
    measure VARCHAR,
    hs_code VARCHAR,
    row_context_id VARCHAR,
    column_context_id VARCHAR,
    value_number DOUBLE NOT NULL,
    unit_hint VARCHAR,
    UNIQUE (file_id, sheet_index, row_num, col_num)
);
COMMENT ON TABLE observation IS 'Numeric measure cells from all parsed workbooks and PDF tables, excluding detected identifiers and period headers. year, flow, measure and hs_code are populated when safely inferred; contexts preserve the full source semantics.';
COMMENT ON COLUMN observation.flow IS 'export | import | mutual | total; inferred from row/column labels, unambiguous sheet headings and the thematic publication direction.';
COMMENT ON COLUMN observation.measure IS 'quantity | value | weight | share | importer_count; NULL when the source meaning is ambiguous.';
COMMENT ON COLUMN observation.year IS 'Inferred from period headers or numeric first-column year cells, with a single explicit publication-title year as fallback. Text product codes are not years. Historical periods outside the title are retained; NULL when ambiguous.';
COMMENT ON COLUMN observation.hs_code IS 'Zero-padded CN FEA code detected in an identifier column of the same row; three-digit numeric legacy codes are padded to four digits.';
COMMENT ON COLUMN observation.unit_hint IS 'Source unit label applicable to the observation column or row; NULL when multiple source units cannot be assigned unambiguously.';

CREATE TABLE declaration_method_share (
    item_id INTEGER NOT NULL,
    source_row INTEGER NOT NULL,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    method VARCHAR NOT NULL,
    share_pct DOUBLE,
    PRIMARY KEY (item_id, source_row, method)
);
COMMENT ON TABLE declaration_method_share IS 'HTML section 10: percentage of declarations submitted by self-declaration and through a customs broker.';

CREATE TABLE inspection_stat (
    item_id INTEGER NOT NULL,
    source_row INTEGER NOT NULL,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    inspection_cases INTEGER,
    share_pct DOUBLE,
    PRIMARY KEY (item_id, source_row)
);
COMMENT ON TABLE inspection_stat IS 'HTML section 11: product inspection cases and their share of all cases. Duplicate source rows are retained with distinct source_row keys.';

CREATE TABLE trade_facilitation_note (
    item_id INTEGER NOT NULL,
    year INTEGER,
    month INTEGER NOT NULL,
    note_hy VARCHAR,
    note_ru VARCHAR,
    note_en VARCHAR,
    PRIMARY KEY (item_id, month)
);
COMMENT ON TABLE trade_facilitation_note IS 'HTML section 12: monthly notes explaining whether the averaged trade-facilitation indicators were reported.';

CREATE TABLE qc_html_row (
    type_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    source_row INTEGER NOT NULL,
    year INTEGER,
    quarter INTEGER,
    status VARCHAR NOT NULL,
    reason VARCHAR,
    raw_values VARCHAR,
    PRIMARY KEY (type_id, item_id, source_row)
);
COMMENT ON TABLE qc_html_row IS 'Audit of quarterly HTML rows and monthly trade-facilitation notes, including raw text and parsing status. A FAIL means the row was not silently dropped.';
