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

CREATE TABLE qc_observation_without_context AS
SELECT file_id, sheet_index, count(*) AS n_observations
FROM observation
WHERE row_context_id IS NULL AND column_context_id IS NULL
GROUP BY ALL ORDER BY n_observations DESC;
COMMENT ON TABLE qc_observation_without_context IS 'Observations for which neither a row nor a column label could be inferred; values remain available through raw_table_cell.';

CREATE TABLE qc_summary AS
WITH checks AS (
    SELECT 'source_parse_errors' AS check_name, count(*) AS n FROM meta_file WHERE parse_status = 'error'
    UNION ALL SELECT 'untranslated_context_labels', count(*) FROM qc_untranslated_label
    UNION ALL SELECT 'missing_item_title_translations', count(*) FROM meta_item WHERE title_hy IS NOT NULL AND (title_ru IS NULL OR title_en IS NULL)
    UNION ALL SELECT 'orphan_observations', count(*) FROM observation o WHERE NOT EXISTS (SELECT 1 FROM raw_table_cell c WHERE c.file_id = o.file_id AND c.sheet_index = o.sheet_index AND c.row_num = o.row_num AND c.col_num = o.col_num)
    UNION ALL SELECT 'pdf_without_tables', count(*) FROM qc_pdf_without_tables
    UNION ALL SELECT 'duplicate_inspection_periods', count(*) FROM qc_duplicate_inspection_period
    UNION ALL SELECT 'observations_without_context', coalesce(sum(n_observations), 0) FROM qc_observation_without_context
)
SELECT check_name, n AS n_issues,
       CASE WHEN check_name IN ('source_parse_errors', 'untranslated_context_labels', 'missing_item_title_translations', 'orphan_observations') AND n > 0 THEN 'FAIL'
            WHEN n > 0 THEN 'WARN' ELSE 'OK' END AS status
FROM checks;
COMMENT ON TABLE qc_summary IS 'Build quality gates. FAIL requires correction; WARN describes a source limitation or a known source anomaly.';
