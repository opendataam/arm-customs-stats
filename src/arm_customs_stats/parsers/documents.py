from __future__ import annotations

import math
import zipfile
from collections import defaultdict
from pathlib import Path

import pdfplumber
from lxml import etree

from .armsccii import decode_text
from .excel import SourceCell, SourceSheet, make_cell

_PDF_DUPLICATE_TOLERANCE = 0.5


def _deduplicate_page(page):
    buckets = defaultdict(list)

    def unique(obj):
        if obj.get("object_type") != "char":
            return True
        x, y = obj["x0"], obj["top"]
        bx, by = math.floor(x / _PDF_DUPLICATE_TOLERANCE), math.floor(y / _PDF_DUPLICATE_TOLERANCE)
        base = (obj["text"], obj.get("fontname"), round(obj.get("size", 0), 2))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for old_x, old_y in buckets.get((base, bx + dx, by + dy), []):
                    if abs(x - old_x) <= _PDF_DUPLICATE_TOLERANCE and abs(y - old_y) <= _PDF_DUPLICATE_TOLERANCE:
                        return False
        buckets[(base, bx, by)].append((x, y))
        return True

    return page.filter(unique)


def read_pdf(path: Path, lang: str = "hy") -> list[tuple[int, str]]:
    pages = []
    with pdfplumber.open(path) as pdf:
        for index, page in enumerate(pdf.pages, 1):
            text = _deduplicate_page(page).extract_text() or ""
            pages.append((index, "\n".join(decode_text(line, lang) or "" for line in text.splitlines())))
    return pages


def read_pdf_tables(path: Path, lang: str = "hy") -> list[SourceSheet]:
    result = []
    with pdfplumber.open(path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            clean_page = _deduplicate_page(page)
            tables = [table for table in clean_page.extract_tables() if table and max(len(row) for row in table) > 1]
            if not tables:
                continue
            groups = {}
            for table in tables:
                width = max(len(row) for row in table)
                groups.setdefault(width, []).append(table)
            for group_num, (width, grouped_tables) in enumerate(groups.items(), 1):
                cells: list[SourceCell] = []
                row_num = 0
                for table in grouped_tables:
                    for row in table:
                        row_num += 1
                        for col_num, value in enumerate(row, 1):
                            if value is not None and str(value).strip():
                                cells.append(make_cell(row_num, col_num, str(value), lang=lang))
                sheet_name = f"page_{page_num:04d}" if len(groups) == 1 else f"page_{page_num:04d}_table_{group_num}"
                result.append(SourceSheet(sheet_name, len(result), "visible", cells))
    return result


def read_docx(path: Path) -> list[tuple[int, str]]:
    with zipfile.ZipFile(path) as archive:
        root = etree.fromstring(archive.read("word/document.xml"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs = ["".join(node.itertext()) for node in root.xpath("//w:p", namespaces=ns)]
    return [(1, "\n".join(paragraphs))]


def read_document(path: Path, ext: str, lang: str = "hy") -> list[tuple[int, str]]:
    if ext == "pdf":
        return read_pdf(path, lang)
    if ext == "docx":
        return read_docx(path)
    raise ValueError(f"Unsupported document format: {ext}")
