# Maintenance

**English** | [Հայերեն](../hy/maintenance.md) | [Русский](../ru/maintenance.md)

## Rebuild the delivered snapshot

Requirements: Python 3.10+, `make`; `uv` is used when available. No browser, external translation account or sibling
repository is required.

```bash
make install
make fetch       # existing files are reused and checksums are recalculated
make build
make docs
make notebooks
make verify
make snapshot
make test
make lint
```

`make install` uses the hash-pinned `requirements.lock`; regenerate it after dependency changes with `make lock` (requires
`uv`). `make build` is offline after the documents have been downloaded. It validates every cached file against the
catalogued size and SHA-256 before parsing and always creates a new database. Do not delete a source merely because its
layout changed: `meta_file.parse_status` and `qc_summary` are the audit trail. Run `make reference` only when refreshing
the HS reference from the official EEC PDFs is intended; it updates the reference CSV files and their URL/hash manifest.

## Collect a new website snapshot

```bash
make all
```

This runs `catalog → fetch → build → docs → notebooks → verify → test → lint → snapshot`. `catalog` archives all three page and API language versions and
rewrites `data/catalog/`; `fetch` downloads only missing files. To force every HTTP download, run
`.venv/bin/python -m arm_customs_stats fetch --force` instead.

Before publishing an update, review changes to the versioned manifests, reference files and `data/snapshot/`. Raw documents
and the uncompressed working DuckDB are ignored by git; the compressed database, Parquet files and snapshot manifest are
versioned. Every file must remain below GitHub's 100 MiB per-file limit. Commit the regenerated snapshot with the code.
For long-term archiving, additionally retain `data/raw/` with pages, API JSON and source documents, plus SHA-256 checksums.

## Release

Update `pyproject.toml` and `CHANGELOG.md`, regenerate the data dictionary, execute the notebooks and create the portable
snapshot. Before tagging, require `make verify`, `make test` and `make lint` to pass and verify every Parquet object and
DuckDB hash against `data/snapshot/manifest.json`. Commit the code, reference files, documentation and snapshot together,
then push the branch and an annotated `vX.Y.Z` tag. Create the GitHub release with `gh release create`, attaching
`data/snapshot/arm_customs_stats.duckdb.zst`, `data/snapshot/manifest.json` and a ZIP of `data/snapshot/parquet/`.
Document data-migration consequences and remaining source warnings in the release notes.

## New years and sections

No year list is hard-coded. New publication groups and new `window.types` entries are discovered automatically. Existing
Excel/PDF layouts are handled by the generic cell/context parser without a year-specific branch.

After every update inspect:

1. `source_parse_errors` — all documents must parse;
2. `observations_without_context` — new layout families may need header-inference improvements;
3. `untranslated_context_labels` and `missing_item_title_translations` — complete the dictionaries;
4. `pdf_without_tables` — confirm that each new PDF is prose rather than a missed table;
5. source duplicate/revision warnings before publishing analytical totals.

## Add or revise translations

For an individual label, add its Armenian, Russian and English text to `data/reference/labels.csv`. Use the normalized
Unicode Armenian text shown by `qc_untranslated_label.source_text`, not the legacy ARMSCII string. CSV fields containing
commas must be quoted. Exact and punctuation/whitespace-normalized matches are supported.

For a recurring document title, update `src/arm_customs_stats/title_translations.py`. Translate the stable phrase once;
keep years, quarters and months in the suffix rules. Official source translations take precedence in `meta_item`.

For countries or CN FEA names, prefer the reference CSV files over one-off aliases. If refreshing them from
`arm-ext-trade`, record the new reference snapshot in `data/reference/README.txt` and in all three `sources.md` files.

Run `make translate && make verify` to refresh translations in an existing database, or `make build && make verify` for a full reproducibility check. Do not use a fallback that copies Armenian into the
Russian or English field: missing values are intentional quality signals.

## Parser changes

- Binary detection is in `fetch.py`; XLS/XLSX/XML reading is in `parsers/excel.py` and `parsers/xlsx_reader.py`.
- ARMSCII and repeated-PDF-character repair is in `parsers/armsccii.py`.
- PDF table and text extraction is in `parsers/documents.py`.
- Header paths, numeric roles and year/flow/measure inference are in `parsers/context.py`.
- HTML-specific typed tables are in `parsers/inline.py`.
- Schema, views and quality checks are in `sql/`; generated documentation must not be edited manually.

After a parser change, run `make test`, compare row counts and representative known values against the previous database,
then inspect `qc_observation_without_context`, `qc_identifier_observation`, `qc_country_column_context`,
`qc_bilingual_comparison` and `qc_attribute_coverage`. Preserve raw coordinates when changing observation logic so existing
provenance joins remain valid.
