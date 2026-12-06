# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-12-06

### Added

- Atomic portable snapshots containing every DuckDB table and view as Zstandard-compressed Parquet, a compressed
  `.duckdb.zst` database, and a manifest with schemas, row counts, data fingerprints, file sizes and SHA-256 hashes.
- Reproducible `make snapshot` and `make decompress` commands with Parquet equivalence checks and verified DuckDB
  decompression round trips.

### Changed

- Version the Zstandard-compressed DuckDB and Parquet snapshot in GitHub while keeping the uncompressed working database
  and raw downloads ignored. Zstandard level 22 keeps the compressed database below GitHub's 100 MiB per-file limit.
- Rebuild the normalized dataset to 3,532,397 observations by excluding 56,800 identifier and section-code cells while
  preserving all 6,980,522 source cells and every value of the retained observations. Reduce unknown years from 129,541
  to 5,138 and unknown trade flows from 3,025,931 to 4,138.

### Fixed

- Restore quarterly HTML rows that contain Armenian decimal dots or comma-grouped inspection counts. Audit every source
  quarter in `qc_html_row` and add value, source-cell consistency and declaration-share quality gates.
- Reject composite whitespace-separated PDF values instead of silently combining them into one number; recognize valid
  thousands groups in the shared numeric parser.
- Deduplicate PDF glyphs only when text, font, size and position match within a small tolerance. Retain table sections
  of different widths as separately named sheets instead of dropping narrower tables.
- Stop treating text product codes, identifiers, organization names and free-text product descriptions as observation
  years while preserving real historical periods from table headers. Add a provenance-aware warning for unsupported
  year conflicts instead of truncating data to title years.
- Separate row sections from column headers using real merged-cell ranges, preserve first-section countries and prevent
  repeated text or numeric identifiers from becoming observations. Recover unambiguous sheet years and trade flows and
  assign row/column-specific units instead of sheet-wide multi-unit hints.
- Restore the December 2025 HTML note, audit every monthly note row, fill HTML-only titles and expose their source URL.
- Refresh Russian HS4/HS10 names from official EEC PDFs with a hashed manifest, restore chapter 93, pad legacy HS codes
  and expose explicit parent-HS4 name fallback for languages without an official HS10 list.
- Add regression tests and quality gates for identifier facts, country-context contamination, attribute coverage,
  bilingual editions, monthly source gaps, granularity and HS reference integrity. Compare bilingual source and
  normalized values independently.
- Validate cached source size and SHA-256 before every build, make downloads atomic, record content changes at stable
  URLs and pin the complete dependency set in `requirements.lock`.
- Run regression tests and lint in `make all` and refuse to publish portable snapshots while any quality gate is `FAIL`.

## [0.1.0] - 2026-12-03

### Added

- Reproducible collection of the State Revenue Committee customs statistics section, including all three website
  language versions, dynamic API responses, source catalogs and SHA-256 checksums.
- Complete source snapshot: 15 thematic sections, 112 publication groups, 809 items and 798 downloadable documents,
  plus HTML-only tables.
- DuckDB database with provenance metadata, lossless source cells, normalized observations, trilingual row and column
  contexts, reference dimensions, analytical views and data-quality checks.
- Readers for legacy XLS, XLSX, PDF tables and DOCX text, including ARMSCII-8 and Windows-1251 decoding and repair of
  repeated PDF characters.
- Armenian, Russian and English publication titles and statistical labels, local country/CN FEA reference snapshots,
  curated translation dictionaries and explicit source-only categories for proper names and free-text descriptions.
- Typed tables and views for declaration-method shares, product inspections and monthly trade-facilitation notes.
- English, Armenian and Russian documentation, source inventories and a generated DuckDB data dictionary.
- Executable Jupyter notebooks in all three languages with SQL examples, saved outputs and visualizations of declaration
  methods, inspections, gold values, overall commodity structure and trade structure for selected partner countries.
- Reproducible Make targets for collection, building, translation, documentation, notebook execution, JupyterLab and
  verification.
