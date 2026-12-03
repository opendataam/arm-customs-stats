CREATE VIEW v_observation AS
SELECT
    o.observation_id,
    t.type_id,
    t.title_hy AS type_hy,
    t.title_ru AS type_ru,
    t.title_en AS type_en,
    i.item_id,
    i.title_hy AS item_hy,
    i.title_ru AS item_ru,
    i.title_en AS item_en,
    p.year AS publication_year,
    o.file_id,
    o.year,
    o.flow,
    CASE o.flow WHEN 'export' THEN 'Արտահանում' WHEN 'import' THEN 'Ներմուծում' WHEN 'mutual' THEN 'Փոխադարձ առևտուր' WHEN 'total' THEN 'Ընդամենը' END AS flow_hy,
    CASE o.flow WHEN 'export' THEN 'Экспорт' WHEN 'import' THEN 'Импорт' WHEN 'mutual' THEN 'Взаимная торговля' WHEN 'total' THEN 'Всего' END AS flow_ru,
    CASE o.flow WHEN 'export' THEN 'Export' WHEN 'import' THEN 'Import' WHEN 'mutual' THEN 'Mutual trade' WHEN 'total' THEN 'Total' END AS flow_en,
    o.measure,
    o.hs_code,
    h.name_hy AS hs_name_hy,
    h.name_ru AS hs_name_ru,
    h.name_en AS hs_name_en,
    s.sheet_name,
    o.row_num,
    o.col_num,
    rc.text_hy AS row_hy,
    rc.text_ru AS row_ru,
    rc.text_en AS row_en,
    cc.text_hy AS column_hy,
    cc.text_ru AS column_ru,
    cc.text_en AS column_en,
    o.value_number,
    o.unit_hint,
    f.url AS source_url
FROM observation o
JOIN meta_item i USING (item_id)
JOIN meta_type t USING (type_id)
JOIN meta_publication p USING (publication_id)
JOIN meta_file f USING (file_id)
LEFT JOIN dim_hs h ON h.hs_code = o.hs_code
JOIN meta_sheet s ON s.file_id = o.file_id AND s.sheet_index = o.sheet_index
LEFT JOIN dim_context rc ON rc.context_id = o.row_context_id
LEFT JOIN dim_context cc ON cc.context_id = o.column_context_id;
COMMENT ON VIEW v_observation IS 'Main trilingual view of every numeric workbook observation with its source and row/column context.';

CREATE VIEW v_declaration_method_share AS
SELECT d.*, p.year AS publication_year,
       CASE d.method WHEN 'self_declaration' THEN 'Ինքնահայտարարագրման միջոցով' ELSE 'Մաքսային միջնորդի միջոցով' END AS method_hy,
       CASE d.method WHEN 'self_declaration' THEN 'Самостоятельное декларирование' ELSE 'Через таможенного представителя' END AS method_ru,
       CASE d.method WHEN 'self_declaration' THEN 'Self-declaration' ELSE 'Through a customs broker' END AS method_en
FROM declaration_method_share d
JOIN meta_item i USING (item_id)
JOIN meta_publication p USING (publication_id);
COMMENT ON VIEW v_declaration_method_share IS 'Declaration-method percentages with method names in Armenian, Russian and English.';

CREATE VIEW v_inspection_stat AS
SELECT s.*, p.year AS publication_year
FROM inspection_stat s
JOIN meta_item i USING (item_id)
JOIN meta_publication p USING (publication_id);
COMMENT ON VIEW v_inspection_stat IS 'Inspection counts and shares; publication_year identifies the website edition.';

CREATE VIEW v_sources AS
SELECT t.type_id, t.title_hy AS type_hy, t.title_ru AS type_ru, t.title_en AS type_en,
       p.publication_id, p.year, p.is_archive, i.item_id,
       i.title_hy AS item_hy, i.title_ru AS item_ru, i.title_en AS item_en,
       l.lang AS file_lang, f.file_id, f.ext, f.size_bytes, f.sha256, f.parse_status, f.url
FROM meta_item i
JOIN meta_type t USING (type_id)
JOIN meta_publication p USING (publication_id)
LEFT JOIN meta_item_file l USING (item_id)
LEFT JOIN meta_file f USING (file_id);
COMMENT ON VIEW v_sources IS 'Trilingual inventory of all downloadable documents and HTML-only items.';

CREATE VIEW v_label_translation_coverage AS
SELECT count(*) AS labels,
       count(text_hy) AS hy,
       count(text_ru) AS ru,
       count(text_en) AS en,
       round(100.0 * count(text_ru) / nullif(count(*), 0), 2) AS ru_pct,
       round(100.0 * count(text_en) / nullif(count(*), 0), 2) AS en_pct,
       count(*) FILTER (WHERE translation_method = 'proper name (source form)') AS proper_name_labels,
       count(*) FILTER (WHERE translation_method LIKE 'source %') AS source_only_labels,
       count(*) FILTER (WHERE translation_method = 'untranslated') AS untranslated_labels
FROM dim_label;
COMMENT ON VIEW v_label_translation_coverage IS 'Number and percentage of atomic source labels translated into each language.';
