# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Atomic portable snapshots containing every DuckDB table and view as Zstandard-compressed Parquet, a compressed
  `.duckdb.zst` database, and a manifest with schemas, row counts, data fingerprints, file sizes and SHA-256 hashes.
- Reproducible `make snapshot` and `make decompress` commands with Parquet equivalence checks and verified DuckDB
  decompression round trips.

### Changed

- Version the Zstandard-compressed DuckDB and Parquet snapshot in GitHub while keeping the uncompressed working database
  and raw downloads ignored. Zstandard level 22 keeps the compressed database below GitHub's 100 MiB per-file limit.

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
