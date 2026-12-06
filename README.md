# Armenia customs statistics in DuckDB

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

A reproducible collection, normalization and trilingual publication of the customs statistics released by the **State
Revenue Committee of the Republic of Armenia**: <https://src.am/am/customStatisticsPage?id=128>.

The snapshot contains the complete section as of **3 December 2026**: 15 thematic types, 112 publication groups, 809
items and **798 source documents** (581 XLS, 190 XLSX, 26 PDF and 1 DOCX), plus HTML-only tables. Publications cover
2002–2026; the latest year may be incomplete. Original documents, source cells, normalized observations, translations,
provenance and quality checks are kept separately.

## Build and use

```bash
make install   # project-local .venv; Python 3.10+
make all       # catalog -> download -> DuckDB -> docs/notebooks -> verification -> portable snapshot
```

For an offline rebuild of the downloaded snapshot:

```bash
make fetch     # verify cached files, download only missing documents
make build
make docs
make verify
make test
make lint
```

`make install` uses the hash-pinned `requirements.lock`; update it with `make lock` after dependency changes. `make build`
checks every source file against the catalogued size and SHA-256 before parsing. Run `make reference` to refresh Russian
HS names from official EEC PDFs and update their provenance manifest.

The result is **`data/arm_customs_stats.duckdb`**. Open it with any DuckDB client:

```bash
duckdb data/arm_customs_stats.duckdb -readonly -c \
  "SELECT year, quarter, method_en, share_pct FROM v_declaration_method_share ORDER BY year, quarter, method_en"
```

Or use Python:

```python
import duckdb
con = duckdb.connect("data/arm_customs_stats.duckdb", read_only=True)
rows = con.execute("""
    SELECT item_en, year, row_en, column_en, value_number, unit_hint, source_url
    FROM v_observation
    WHERE hs_code = '7108' AND year = 2025 AND type_id = 4 AND measure = 'value'
      AND item_en ILIKE '%commodity group%'
""").fetchall()
```

`make translate` refreshes dictionaries in an existing database without reparsing all documents. A full `make build`
remains the reproducibility check.

## Portable Parquet and Zstandard snapshots

```bash
make snapshot
```

The command atomically creates `data/snapshot/` containing:

- `parquet/tables/*.parquet` and `parquet/views/*.parquet` — every DuckDB table and view, with Parquet-level Zstandard
  compression;
- `arm_customs_stats.duckdb.zst` — the complete DuckDB file compressed with Zstandard level 22;
- `manifest.json` — schemas, row counts, data fingerprints, sizes and SHA-256 hashes for every artifact.

Parquet files can be queried directly without restoring the database:

```sql
SELECT item_id, year, row_en, column_en, value_number, unit_hint
FROM 'data/snapshot/parquet/views/v_observation.parquet'
WHERE hs_code = '7108' AND year = 2025
LIMIT 20;
```

The working database remains `data/arm_customs_stats.duckdb`. To restore it when the file is absent, run
`make decompress`. DuckDB does not open `.duckdb.zst` directly. To replace an existing generated database explicitly:

```bash
.venv/bin/python -m arm_customs_stats decompress --force
```

Snapshot creation verifies every Parquet schema, row count and data fingerprint, then decompresses the archive, checks
its SHA-256 and opens the restored DuckDB. Existing snapshots remain untouched if creation fails. The uncompressed working
database and raw downloads are ignored by git. The compressed database, Parquet files and manifest in `data/snapshot/`
are versioned so GitHub contains the portable dataset. Each file stays below GitHub's 100 MiB per-file limit; commit the
regenerated snapshot together with the code.

## Jupyter notebooks

| language | notebook |
|---|---|
| English | [docs/en/examples.ipynb](docs/en/examples.ipynb) |
| Հայերեն | [docs/hy/examples.ipynb](docs/hy/examples.ipynb) |
| Русский | [docs/ru/examples.ipynb](docs/ru/examples.ipynb) |

The notebooks explain the schema and aggregation rules, run SQL against the real DuckDB file, inspect declaration and
inspection time series, visualize commodity structure overall and for Russia, China, Germany and Iran, compare gold values across editions, trace a value to its source cell and visualize the results.
They are stored with tables and plots, so they can be read directly without starting Jupyter.

To install the notebook dependencies and execute all three versions in place:

```bash
make install       # also run this to update an existing .venv
make notebooks     # runs EN + HY + RU, saves query results and five plots per notebook
```

For interactive work:

```bash
make lab           # JupyterLab, file browser rooted at the repository; open docs/<lang>/examples.ipynb
```

Or open one notebook directly:

```bash
.venv/bin/jupyter lab --config scripts/jupyter_lab_config.py docs/en/examples.ipynb
```

Select **Python 3 (ipykernel)** from `.venv` and run all cells from top to bottom. The connection is read-only. After
`make build`, restart the kernel so it opens the new database file. `make all` executes the notebooks after building.

Maintainers can change `scripts/generate_notebooks.py` and run `make notebook-templates && make notebooks`.
**Regenerating templates overwrites manual notebook edits**; `make notebooks` alone preserves the source cells and only
refreshes outputs.

## Main objects

| object | contents |
|---|---|
| `v_observation` | numeric facts with trilingual item titles and row/column contexts, year, flow, measure, HS code, unit and source URL |
| `observation` | normalized facts with source workbook/PDF-page coordinates |
| `raw_table_cell` | every non-empty Excel or extracted PDF table cell, including raw ARMSCII and normalized Unicode text |
| `raw_html_cell` | all HTML table cells, including merged-cell dimensions |
| `v_declaration_method_share` | self-declaration and customs-broker shares by quarter |
| `v_inspection_stat` | inspection counts and shares by quarter |
| `trade_facilitation_note` | monthly reporting notes in Armenian, Russian and English |
| `dim_label`, `dim_context` | atomic and composed trilingual labels with translation provenance |
| `dim_country`, `dim_hs`, `dim_hs_section` | local reference snapshots derived from `arm-ext-trade`/Armstat |
| `meta_*` | source types, editions, items, files, checksums, worksheets and extracted document text |
| `qc_*` | parsing, translation, provenance and source-anomaly checks |

**Do not sum all observations by year.** The collection retains multiple editions, totals and detail rows, different
units and overlapping sheets. Select an `item_id`, inspect its contexts and unit first. `year` is the data year;
`publication_year` identifies the website edition. Values are not converted between currencies or units.

## Repository layout

```text
├── Makefile                       pipeline and verification commands
├── pyproject.toml                 package and dependencies
├── src/arm_customs_stats/
│   ├── catalog.py, fetch.py       website/API discovery and complete document download
│   ├── build.py                   atomic DuckDB build
│   ├── translations.py            exact/reference/period translation logic
│   ├── title_translations.py      reviewed recurring document-title templates
│   ├── translations_store.py      fast translation refresh in an existing DB
│   ├── docs.py, verify.py         generated inventories/dictionary and quality gates
│   └── parsers/                   XLS/XLSX, PDF/DOCX, ARMSCII, HTML and header contexts
├── scripts/                       notebook templates, execution and JupyterLab settings
├── sql/
│   ├── schema.sql                 tables and catalog comments
│   ├── views.sql                  trilingual analytical views
│   └── qc.sql                     data-quality tables and summary
├── data/
│   ├── catalog/                   versioned source manifests and SHA-256 values
│   ├── reference/                 local trilingual country/HS references and curated labels
│   ├── raw/                       downloaded snapshot (ignored by git, required offline)
│   ├── arm_customs_stats.duckdb   generated working database (ignored by git)
│   └── snapshot/                  versioned Parquet, compressed DuckDB and manifest
└── docs/
    ├── en/, hy/, ru/              documentation, generated inventories and examples.ipynb
    └── data_dictionary.md         generated table/column dictionary and row counts
```

## Documentation

| document | contents |
|---|---|
| [Sources](docs/en/sources.md) | website/API, complete scope, formats, ARMSCII, languages and reference provenance |
| [Database](docs/en/database.md) | design, schema, aggregation rules and example queries |
| [Examples notebook](docs/en/examples.ipynb) | SQL and visualisation with saved outputs ([HY](docs/hy/examples.ipynb), [RU](docs/ru/examples.ipynb)) |
| [Data quality](docs/en/data_quality.md) | verification results, source anomalies and limitations |
| [Maintenance](docs/en/maintenance.md) | updates, new layouts, translation workflow and releases |
| [Inventory](docs/en/inventory.md) | every item and source URL, generated in all three languages |
| [Data dictionary](docs/data_dictionary.md) | every table/view column and current row count |

Armenian versions are in `docs/hy/` and Russian versions in `docs/ru/`.

## Translation and quality policy

Official section titles are supplied by SRC. Country and CN FEA names use the local `arm-ext-trade` reference snapshot;
recurring document titles and statistical labels use reviewed templates and `data/reference/labels.csv`. Translation
methods are recorded in the database. Missing translations are quality-check failures, not silently copied Armenian.
Proper names, declaration-specific product/brand descriptions and malformed source fragments are explicit exceptions:
their `translation_method` says `source form`, `not translated` or `source error`, and they are reported separately.

Legacy ARMSCII text and repeated PDF glyphs are normalized only in derived fields; originals remain unchanged. Source
errors and duplicates are retained and documented. See [data quality](docs/en/data_quality.md).

No open-data licence was identified in the source metadata. Attribution and original URLs are preserved; check reuse
rights with the publisher.
