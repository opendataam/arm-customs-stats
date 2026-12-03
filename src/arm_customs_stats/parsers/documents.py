from __future__ import annotations

import zipfile
from pathlib import Path

import pdfplumber
from lxml import etree
from pypdf import PdfReader

from .armsccii import decode_text
from .excel import SourceCell, SourceSheet, make_cell


def read_pdf(path: Path, lang: str = "hy") -> list[tuple[int, str]]:
    pages = []
    for index, page in enumerate(PdfReader(path).pages, 1):
        text = page.extract_text() or ""
        pages.append((index, "\n".join(decode_text(line, lang) or "" for line in text.splitlines())))
    return pages


def read_pdf_tables(path: Path, lang: str = "hy") -> list[SourceSheet]:
    result = []
    with pdfplumber.open(path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            tables = [table for table in page.extract_tables() if table and max(len(row) for row in table) > 1]
            if not tables:
                continue
            width = max(max(len(row) for row in table) for table in tables)
            cells: list[SourceCell] = []
            row_num = 0
            for table in tables:
                if max(len(row) for row in table) != width:
                    continue
                for row in table:
                    row_num += 1
                    for col_num, value in enumerate(row, 1):
                        if value is not None and str(value).strip():
                            cells.append(make_cell(row_num, col_num, str(value), lang=lang))
            result.append(SourceSheet(f"page_{page_num:04d}", len(result), "visible", cells))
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
