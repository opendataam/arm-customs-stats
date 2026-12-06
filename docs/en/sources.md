# Data sources

**English** | [Հայերեն](../hy/sources.md) | [Русский](../ru/sources.md)

## Publisher and scope

The publisher is the **State Revenue Committee of the Republic of Armenia** (SRC). The source section is
[Customs statistics](https://src.am/am/customStatisticsPage?id=128), also available through its
[Russian](https://src.am/ru/customStatisticsPage?id=128) and
[English](https://src.am/en/customStatisticsPage?id=128) page shells.

This repository collects the complete section snapshot as of **3 December 2026**: 15 thematic types, 112 current or
archive publication groups, 809 items and 798 unique downloadable documents. It does not select individual years or
tables. HTML-only tables are included as well.

| type_id | source section |
|---:|---|
| 1 | Foreign trade by products |
| 2 | Foreign trade by countries |
| 3 | Foreign trade by types of transport |
| 4 | Export statistics |
| 5 | Import statistics |
| 6 | Methods of determining customs value |
| 7 | Selected goods imported into Armenia |
| 8 | Imported electric-motor vehicles |
| 9 | Methodological clarifications |
| 10 | Shares by customs declaration method |
| 11 | Product inspection cases and shares |
| 12 | Trade-facilitation reporting notes |
| 13 | Strategically important or sensitive goods |
| 99 | Customs statistics archive, 2002–2016 |
| 101 | Imported domestic live pigs |

The [inventory](inventory.md) lists every item, file, language, checksum-related parsing status and source URL.

## How the website is collected

The visible page is a Vue application. Its HTML contains `window.types`, a JSON array of thematic sections, and the
route `/{locale}/getCustomContent`. The collector performs these requests:

```text
GET /am/customStatisticsPage?id=128
GET /ru/customStatisticsPage?id=128
GET /en/customStatisticsPage?id=128
GET /{locale}/getCustomContent?typeId={type_id}
```

`content` contains current publications and `archiveContent` contains dated editions. Every JSON response is saved
unchanged under `data/raw/api/{lang}/type_{type_id}.json`; page HTML is saved under `data/raw/pages/`.

The JSON is normalized into versioned manifests in `data/catalog/`:

- `types.json`, `publications.json`, `items.json` — section, edition and item metadata;
- `files.json` — unique source URL, file identifier, extension, byte size, SHA-256 and detected binary format;
- `file_links.json` — the language and item associated with each file;
- `pages.json`, `summary.json` — page provenance and collection totals.

A file identifier is `f` plus the first 16 hexadecimal characters of the source URL's SHA-256. It is stable as long as
the URL remains unchanged. Source timestamps and collection timestamps are kept separately.

## Formats and encodings

| format | files | treatment |
|---|---:|---|
| legacy `.xls` (OLE) | 581 | read with `xlrd`; non-empty cells and values are preserved |
| Office Open XML (`.xlsx`, `.docx`) | 191 | worksheets are streamed from XML; DOCX text is extracted |
| PDF | 26 | text and ruled tables are extracted with `pdfplumber`, with spatial de-duplication of repeated characters |

Many older workbooks and PDFs contain **ARMSCII-8**, not Unicode Armenian. Their original strings are retained in
`raw_table_cell.text_raw`; normalized Unicode is in `text_clean`. The decoder handles legacy encodings. PDF extraction additionally removes spatially repeated characters and retains table groups of different widths. The original documents are never modified. Thirteen Russian-language workbooks
use a Windows-1251 text layer rather than ARMSCII; `file_links.json` supplies the file language so the build selects the
correct decoder. For example, `òîííà` is restored as `тонна`, not interpreted as Armenian.

One declaration-level workbook contains 184,102 rows with taxpayer identifiers, organization names, HS10 codes and
free-text product/brand descriptions. Statistical labels and generic HS names are translated, but proper names and
unique free-text descriptions are explicitly marked `proper name (source form)` or
`source description (not translated)` rather than presented as machine-translated text.

PDF table extraction follows ruled cells. Header and body tables on one page are vertically combined when their column
counts agree. PDFs containing only prose are documented in `qc_pdf_without_tables`; their extracted text is still in
`meta_document_text`.

## Languages

The website supplies official Armenian, Russian and English titles for the 15 section types. Most individual documents,
however, exist only in Armenian: only a small number of items have Russian files and none provide a complete parallel
English collection. The three website API responses are nevertheless archived to document what was published.

The database therefore distinguishes:

1. **source text** — unchanged metadata and raw cells;
2. **official translations** — supplied by SRC or found in a translated source file;
3. **reference translations** — country and CN FEA names exported from `arm-ext-trade`;
4. **curated translations** — reviewed labels and recurring title templates in this repository;
5. **language-neutral values** — codes, numbers and punctuation, copied to all three language fields.

`translation_method` in `dim_label` records the origin. A missing translation is exposed by `qc_untranslated_label`, not
silently replaced with the Armenian text.

## Reference data

`data/reference/dim_country.csv`, `dim_country_alias.csv`, `dim_hs.csv` and `dim_hs_section.csv` are local, reproducible snapshots exported from
the `arm-ext-trade` project. Their ultimate source is the Statistical Committee of Armenia (Armstat). The reference
snapshot is dated 5 November 2026 and was exported on 3 December 2026. Russian HS4/HS10 names were refreshed from
[official EEC CN FEA PDFs](https://eec.eaeunion.org/comission/department/catr/ett/) on 6 December 2026; URLs, SHA-256
hashes and extraction counts are in `data/reference/eec_tnved_manifest.json`. The build does not require the sibling
repository or its DuckDB file.

The current EEC edition has 12,872 Russian HS10 names and omits 1,136 historical codes present in the Armstat snapshot.
No official full English or Armenian HS10 list was published at the EEC language URLs. `v_observation` therefore uses an
exact name when available and otherwise explicitly inherits the parent HS4 name; `hs_name_hy_level`, `hs_name_ru_level`
and `hs_name_en_level` distinguish inherited names from exact HS10 names. Chapter 93 EN/HY names use the repository's
reviewed source-label translations.

CN FEA codes are strings: leading zeroes matter (`0102`, not `102`). Country codes are integers in the Armstat
reference. Reference names support lookup and translation; they do not overwrite source labels.

## Originals and reuse

The `data/raw/` directory is intentionally ignored by git because it contains the full downloaded snapshot. It is
required for an offline rebuild and is the authoritative copy when extraction and source presentation differ. Manifests
and reference CSV files are versioned so that a snapshot can be audited and collected again.

No open-data licence was found in the collected metadata. Source attribution and the original URL are retained in every
inventory row and in `v_sources`; reuse rights for SRC material should be checked with the publisher.
