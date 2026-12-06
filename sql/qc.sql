CREATE TABLE qc_untranslated_label AS
SELECT l.label_id, coalesce(l.text_hy, l.text_ru, l.text_en) AS source_text,
       l.source_lang, l.translation_method,
       count(DISTINCT cl.context_id) AS context_count
FROM dim_label l
JOIN dim_context_label cl USING (label_id)
WHERE l.text_hy IS NULL OR l.text_ru IS NULL OR l.text_en IS NULL
GROUP BY ALL
ORDER BY context_count DESC, source_text;
COMMENT ON TABLE qc_untranslated_label IS 'Labels used in observation contexts that lack at least one of the three language versions.';

CREATE TABLE qc_pdf_without_tables AS
SELECT f.file_id, f.url, f.size_bytes
FROM meta_file f
WHERE f.ext = 'pdf' AND NOT EXISTS (SELECT 1 FROM meta_sheet s WHERE s.file_id = f.file_id);
COMMENT ON TABLE qc_pdf_without_tables IS 'PDF documents for which no table was extracted; methodological prose PDFs are expected here.';

CREATE TABLE qc_duplicate_inspection_period AS
SELECT item_id, year, quarter, count(*) AS n_rows, string_agg(source_row::VARCHAR, ', ') AS source_rows
FROM inspection_stat
GROUP BY ALL HAVING count(*) > 1;
COMMENT ON TABLE qc_duplicate_inspection_period IS 'Repeated year/quarter rows in the source HTML; source_row distinguishes the retained records.';

CREATE TABLE qc_html_invalid_value AS
SELECT 'declaration' AS dataset, item_id, source_row, 'share_pct' AS field, share_pct AS value_number
FROM declaration_method_share
WHERE share_pct IS NULL OR NOT isfinite(share_pct) OR share_pct < 0 OR share_pct > 100
UNION ALL
SELECT 'inspection_share', item_id, source_row, 'share_pct', share_pct
FROM inspection_stat
WHERE share_pct IS NULL OR NOT isfinite(share_pct) OR share_pct < 0 OR share_pct > 100
UNION ALL
SELECT 'inspection_cases', item_id, source_row, 'inspection_cases', inspection_cases::DOUBLE
FROM inspection_stat
WHERE inspection_cases IS NULL OR NOT isfinite(inspection_cases::DOUBLE) OR inspection_cases < 0 OR floor(inspection_cases) != inspection_cases;
COMMENT ON TABLE qc_html_invalid_value IS 'Non-finite, missing, negative or otherwise invalid values in typed HTML tables.';

CREATE TABLE qc_html_value_mismatch AS
WITH typed AS (
    SELECT 'declaration' AS dataset, item_id, source_row, share_pct AS value_number FROM declaration_method_share
    UNION ALL SELECT 'inspection_share', item_id, source_row, share_pct FROM inspection_stat
    UNION ALL SELECT 'inspection_cases', item_id, source_row, inspection_cases::DOUBLE FROM inspection_stat
), normalized AS (
    SELECT item_id, row_num, col_num, trim(regexp_replace(coalesce(text_hy, ''), '\s*%$', '')) AS source_text
    FROM raw_html_cell
), independent AS (
    SELECT item_id, row_num, col_num,
           CASE
               WHEN regexp_matches(source_text, '^[0-9]+$') THEN CAST(source_text AS DOUBLE)
               WHEN regexp_matches(source_text, '^[0-9]{1,3}([ ,][0-9]{3})+$') THEN CAST(replace(replace(source_text, ' ', ''), ',', '') AS DOUBLE)
               WHEN regexp_matches(source_text, '^[+-]?([0-9]+([.,․][0-9]+)?|[.,․][0-9]+)$') THEN CAST(replace(replace(source_text, '․', '.'), ',', '.') AS DOUBLE)
           END AS value_number
    FROM normalized
)
SELECT t.* FROM typed t
WHERE NOT EXISTS (
    SELECT 1 FROM independent h
    WHERE h.item_id = t.item_id AND h.row_num = t.source_row AND h.value_number = t.value_number
);
COMMENT ON TABLE qc_html_value_mismatch IS 'Typed HTML values not found in raw_html_cell at the same item and source row.';

CREATE TABLE qc_declaration_sum AS
SELECT item_id, year, quarter, count(*) AS n_methods, sum(share_pct) AS total_pct
FROM declaration_method_share
GROUP BY ALL
HAVING count(*) != 2 OR abs(sum(share_pct) - 100) > 0.02;
COMMENT ON TABLE qc_declaration_sum IS 'Declaration quarters that do not contain two methods summing to 100% within source rounding tolerance.';

CREATE TABLE qc_inferred_year_outside_publication AS
SELECT o.observation_id, o.item_id, o.year, p.year AS publication_year, o.file_id, o.sheet_index, o.row_num, o.col_num
FROM observation o
JOIN meta_item i USING (item_id)
JOIN meta_publication p ON p.publication_id = i.publication_id
WHERE o.year IS NOT NULL AND p.year IS NOT NULL AND abs(o.year - p.year) > 1
  AND regexp_matches(coalesce(i.title_hy, ''), '(?:19|20)[0-9]{2}')
  AND NOT contains(coalesce(i.title_hy, ''), o.year::VARCHAR)
  AND NOT EXISTS (
      SELECT 1 FROM raw_table_cell c
      WHERE c.file_id = o.file_id AND c.sheet_index = o.sheet_index
        AND contains(coalesce(c.text_clean, ''), o.year::VARCHAR)
        AND ((c.col_num = o.col_num AND c.row_num < o.row_num)
             OR (c.row_num < o.row_num AND regexp_matches(coalesce(c.text_clean, ''), '(?:19|20)[0-9]{2}թ'))
             OR (c.col_num = 1 AND c.row_num = o.row_num))
  );
COMMENT ON TABLE qc_inferred_year_outside_publication IS 'Inferred years outside publication_year +/- 1 that conflict with title years and lack a supporting source header, explicit Armenian year label or first-column period cell. Historical periods are retained.';

CREATE TABLE qc_observation_without_context AS
SELECT file_id, sheet_index, count(*) AS n_observations
FROM observation
WHERE row_context_id IS NULL AND column_context_id IS NULL
GROUP BY ALL ORDER BY n_observations DESC;
COMMENT ON TABLE qc_observation_without_context IS 'Observations for which neither a row nor a column label could be inferred; values remain available through raw_table_cell.';

CREATE TABLE qc_identifier_observation AS
SELECT o.observation_id, i.type_id, o.item_id, o.file_id, o.sheet_index, o.row_num, o.col_num, o.value_number,
       rc.text_en AS row_context
FROM observation o
JOIN meta_item i USING (item_id)
LEFT JOIN dim_context rc ON rc.context_id = o.row_context_id
WHERE o.col_num = 1 AND o.hs_code IS NULL
  AND regexp_extract(rc.text_en, '(?:^|\| )([0-9]{2,10})(?: \| |$)', 1) != ''
  AND o.value_number = CAST(regexp_extract(rc.text_en, '(?:^|\| )([0-9]{2,10})(?: \| |$)', 1) AS DOUBLE);
COMMENT ON TABLE qc_identifier_observation IS 'Numeric cells that still look like source identifiers copied into observations; expected to be empty after parsing fixes.';

CREATE TABLE qc_country_column_context AS
SELECT o.observation_id, i.type_id, o.item_id, o.file_id, o.sheet_index, o.row_num, o.col_num,
       cc.text_en AS column_context, c.name_en AS country_in_column
FROM observation o
JOIN meta_item i USING (item_id)
JOIN dim_context cc ON cc.context_id = o.column_context_id
JOIN dim_country c ON c.name_en = split_part(cc.text_en, ' | ', 3)
WHERE i.title_en ILIKE '%country and commodity%';
COMMENT ON TABLE qc_country_column_context IS 'Country-commodity observations whose column context contains a row-section country; expected to be empty.';

CREATE TABLE qc_attribute_coverage AS
SELECT i.type_id, count(*) AS observations,
       count(*) FILTER (WHERE o.year IS NULL) AS null_year,
       count(*) FILTER (WHERE o.flow IS NULL) AS null_flow,
       count(*) FILTER (WHERE o.measure IS NULL) AS null_measure,
       count(*) FILTER (WHERE o.unit_hint IS NULL) AS null_unit,
       count(*) FILTER (WHERE o.hs_code IS NULL) AS null_hs_code,
       round(100.0 * count(*) FILTER (WHERE o.year IS NULL) / count(*), 2) AS null_year_pct,
       round(100.0 * count(*) FILTER (WHERE o.flow IS NULL) / count(*), 2) AS null_flow_pct,
       round(100.0 * count(*) FILTER (WHERE o.measure IS NULL) / count(*), 2) AS null_measure_pct
FROM observation o JOIN meta_item i USING (item_id)
GROUP BY i.type_id ORDER BY i.type_id;
COMMENT ON TABLE qc_attribute_coverage IS 'Observed and missing heuristic attributes by thematic section; NULL means unknown, not zero.';

CREATE TABLE qc_hs_reference_gap AS
SELECT o.hs_code, count(*) AS observations, count(DISTINCT o.item_id) AS items,
       min(i.type_id) AS type_id, min(o.item_id) AS example_item_id
FROM observation o JOIN meta_item i USING (item_id)
WHERE o.hs_code IS NOT NULL AND NOT EXISTS (SELECT 1 FROM dim_hs h WHERE h.hs_code = o.hs_code)
GROUP BY o.hs_code ORDER BY observations DESC, o.hs_code;
COMMENT ON TABLE qc_hs_reference_gap IS 'Observation codes absent from dim_hs, including source-specific and historical codes requiring review.';

CREATE TABLE qc_hs_code_shape AS
SELECT o.hs_code, length(o.hs_code) AS digits, count(*) AS observations,
       count(DISTINCT o.item_id) AS items, min(i.type_id) AS type_id
FROM observation o JOIN meta_item i USING (item_id)
WHERE o.hs_code IS NOT NULL AND length(o.hs_code) NOT IN (2, 4, 10) AND i.type_id != 7
GROUP BY ALL ORDER BY digits, o.hs_code;
COMMENT ON TABLE qc_hs_code_shape IS 'Non-standard observation code lengths outside the internal product list in section 7.';

CREATE TABLE qc_hs_name_gap AS
SELECT hs_code, count(*) AS observations, count(DISTINCT item_id) AS items,
       min(hs_code_level) AS code_level,
       min(hs_name_hy_level) AS name_hy_level,
       min(hs_name_ru_level) AS name_ru_level,
       min(hs_name_en_level) AS name_en_level
FROM v_observation
WHERE hs_code IS NOT NULL AND (hs_name_hy IS NULL OR hs_name_ru IS NULL OR hs_name_en IS NULL)
GROUP BY hs_code ORDER BY observations DESC, hs_code;
COMMENT ON TABLE qc_hs_name_gap IS 'Codes for which neither an exact nor an explicitly inherited parent HS name is available in v_observation.';

CREATE TABLE qc_bilingual_comparison AS
WITH pairs AS (
    SELECT item_id FROM meta_item_file GROUP BY item_id HAVING count(*) = 2
), metrics AS (
    SELECT l.item_id, l.lang, l.file_id,
           (SELECT count(c.value_number) FROM raw_table_cell c WHERE c.file_id = l.file_id) AS raw_cells,
           (SELECT sum(c.value_number) FROM raw_table_cell c WHERE c.file_id = l.file_id) AS raw_sum,
           (SELECT count(*) FROM observation o WHERE o.file_id = l.file_id) AS obs_count,
           (SELECT sum(o.value_number) FROM observation o WHERE o.file_id = l.file_id) AS obs_sum
    FROM pairs p JOIN meta_item_file l USING (item_id)
), compared AS (
    SELECT item_id,
           max(file_id) FILTER (WHERE lang = 'hy') AS hy_file_id,
           max(file_id) FILTER (WHERE lang = 'ru') AS ru_file_id,
           coalesce(max(raw_cells) FILTER (WHERE lang = 'hy'), 0) AS raw_cells_hy,
           coalesce(max(raw_cells) FILTER (WHERE lang = 'ru'), 0) AS raw_cells_ru,
           coalesce(max(raw_sum) FILTER (WHERE lang = 'hy'), 0) AS raw_sum_hy,
           coalesce(max(raw_sum) FILTER (WHERE lang = 'ru'), 0) AS raw_sum_ru,
           coalesce(max(obs_count) FILTER (WHERE lang = 'hy'), 0) AS obs_count_hy,
           coalesce(max(obs_count) FILTER (WHERE lang = 'ru'), 0) AS obs_count_ru,
           coalesce(max(obs_sum) FILTER (WHERE lang = 'hy'), 0) AS obs_sum_hy,
           coalesce(max(obs_sum) FILTER (WHERE lang = 'ru'), 0) AS obs_sum_ru
    FROM metrics GROUP BY item_id
)
SELECT *,
       raw_cells_hy = raw_cells_ru AND abs(raw_sum_hy - raw_sum_ru) <= greatest(0.000001, abs(raw_sum_hy) * 0.000000001) AS source_matches,
       obs_count_hy = obs_count_ru AND abs(obs_sum_hy - obs_sum_ru) <= greatest(0.000001, abs(obs_sum_hy) * 0.000000001) AS observations_match
FROM compared;
COMMENT ON TABLE qc_bilingual_comparison IS 'ARM/RU pairs: raw numeric content versus normalized observation counts and sums; mismatches are source or extraction warnings.';

CREATE TABLE qc_monthly_source_gap AS
WITH monthly AS (
    SELECT i.type_id, p.year AS publication_year, i.item_id,
           CASE lower(regexp_extract(i.title_en, 'January|February|March|April|May|June|July|August|September|October|November|December'))
               WHEN 'january' THEN 1 WHEN 'february' THEN 2 WHEN 'march' THEN 3 WHEN 'april' THEN 4
               WHEN 'may' THEN 5 WHEN 'june' THEN 6 WHEN 'july' THEN 7 WHEN 'august' THEN 8
               WHEN 'september' THEN 9 WHEN 'october' THEN 10 WHEN 'november' THEN 11 WHEN 'december' THEN 12
           END AS month_num
    FROM meta_item i JOIN meta_publication p USING (publication_id)
    WHERE i.type_id IN (7, 8)
), bounds AS (
    SELECT type_id, max(year) AS latest_year FROM meta_publication WHERE type_id IN (7, 8) GROUP BY type_id
), expected AS (
    SELECT p.type_id, p.year AS publication_year, r.range AS month_num
    FROM meta_publication p JOIN bounds b ON b.type_id = p.type_id
    CROSS JOIN range(1, 13) AS r
    WHERE p.year >= CASE WHEN p.type_id = 7 THEN 2019 ELSE 2023 END AND p.year < b.latest_year
)
SELECT e.type_id, e.publication_year, e.month_num
FROM expected e LEFT JOIN monthly m ON m.type_id = e.type_id AND m.publication_year = e.publication_year AND m.month_num = e.month_num
WHERE m.item_id IS NULL ORDER BY e.type_id, e.publication_year, e.month_num;
COMMENT ON TABLE qc_monthly_source_gap IS 'Missing monthly source items in established complete-year series: section 7 from 2019 and section 8 from 2023.';

CREATE TABLE qc_granularity_outlier AS
WITH counts AS (
    SELECT i.type_id, p.year AS publication_year, i.item_id, i.title_en, count(o.observation_id) AS observations
    FROM meta_item i JOIN meta_publication p USING (publication_id) LEFT JOIN observation o USING (item_id)
    WHERE i.type_id = 7 GROUP BY ALL
), stats AS (
    SELECT *, median(observations) OVER (PARTITION BY type_id, publication_year) AS median_observations
    FROM counts
)
SELECT *, round(observations / nullif(median_observations, 0), 2) AS ratio_to_median
FROM stats
WHERE publication_year >= 2019 AND observations > 1000 AND observations > median_observations * 10
ORDER BY publication_year, item_id;
COMMENT ON TABLE qc_granularity_outlier IS 'Section 7 publications with an exceptional observation count and potentially different declaration-level granularity.';

CREATE TABLE qc_summary AS
WITH checks AS (
    SELECT 'source_parse_errors' AS check_name, count(*) AS n FROM meta_file WHERE parse_status = 'error'
    UNION ALL SELECT 'untranslated_context_labels', count(*) FROM qc_untranslated_label
    UNION ALL SELECT 'missing_item_title_translations', count(*) FROM meta_item WHERE (title_hy IS NULL AND type_id IN (10, 11, 12)) OR (title_hy IS NOT NULL AND (title_ru IS NULL OR title_en IS NULL))
    UNION ALL SELECT 'orphan_observations', count(*) FROM observation o WHERE NOT EXISTS (SELECT 1 FROM raw_table_cell c WHERE c.file_id = o.file_id AND c.sheet_index = o.sheet_index AND c.row_num = o.row_num AND c.col_num = o.col_num)
    UNION ALL SELECT 'pdf_without_tables', count(*) FROM qc_pdf_without_tables
    UNION ALL SELECT 'duplicate_inspection_periods', count(*) FROM qc_duplicate_inspection_period
    UNION ALL SELECT 'html_unparsed_rows', count(*) FROM qc_html_row WHERE status != 'OK'
    UNION ALL SELECT 'html_invalid_values', count(*) FROM qc_html_invalid_value
    UNION ALL SELECT 'html_value_mismatches', count(*) FROM qc_html_value_mismatch
    UNION ALL SELECT 'declaration_sum_errors', count(*) FROM qc_declaration_sum
    UNION ALL SELECT 'inferred_year_outside_publication', count(*) FROM qc_inferred_year_outside_publication
    UNION ALL SELECT 'observations_without_context', coalesce(sum(n_observations), 0) FROM qc_observation_without_context
    UNION ALL SELECT 'identifier_observations', count(*) FROM qc_identifier_observation
    UNION ALL SELECT 'country_context_errors', count(*) FROM qc_country_column_context
    UNION ALL SELECT 'missing_year_attributes', coalesce(sum(null_year), 0) FROM qc_attribute_coverage
    UNION ALL SELECT 'missing_flow_attributes', coalesce(sum(null_flow), 0) FROM qc_attribute_coverage
    UNION ALL SELECT 'hs_reference_gaps', count(*) FROM qc_hs_reference_gap
    UNION ALL SELECT 'hs_code_shape_warnings', count(*) FROM qc_hs_code_shape
    UNION ALL SELECT 'hs_name_gaps', count(*) FROM qc_hs_name_gap
    UNION ALL SELECT 'bilingual_source_mismatches', count(*) FROM qc_bilingual_comparison WHERE NOT source_matches
    UNION ALL SELECT 'bilingual_observation_mismatches', count(*) FROM qc_bilingual_comparison WHERE NOT observations_match
    UNION ALL SELECT 'monthly_source_gaps', count(*) FROM qc_monthly_source_gap
    UNION ALL SELECT 'granularity_outliers', count(*) FROM qc_granularity_outlier
)
SELECT check_name, n AS n_issues,
       CASE WHEN check_name IN ('source_parse_errors', 'untranslated_context_labels', 'missing_item_title_translations', 'orphan_observations', 'html_unparsed_rows', 'html_invalid_values', 'html_value_mismatches', 'declaration_sum_errors', 'identifier_observations', 'country_context_errors') AND n > 0 THEN 'FAIL'
            WHEN n > 0 THEN 'WARN' ELSE 'OK' END AS status
FROM checks;
COMMENT ON TABLE qc_summary IS 'Build quality gates. FAIL requires correction; WARN describes a source limitation or a known source anomaly.';
