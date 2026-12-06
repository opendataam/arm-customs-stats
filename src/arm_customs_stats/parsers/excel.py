from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import xlrd
from lxml import etree

from .armsccii import decode_text
from .xlsx_reader import Workbook


@dataclass(frozen=True)
class SourceCell:
    row: int
    col: int
    text_raw: str | None
    text_clean: str | None
    value_number: float | None
    value_bool: bool | None
    cell_type: str
    formula: str | None = None


@dataclass(frozen=True)
class SourceSheet:
    name: str
    index: int
    state: str
    cells: list[SourceCell]
    merged_cells: set[tuple[int, int, int, int]] = field(default_factory=set)


def make_cell(row: int, col: int, value, formula: str | None = None, lang: str = "hy") -> SourceCell:
    if isinstance(value, bool):
        return SourceCell(row, col, str(value), str(value), None, value, "boolean", formula)
    if isinstance(value, (int, float)):
        return SourceCell(row, col, str(value), None, float(value), None, "number", formula)
    clean = decode_text(value, lang)
    return SourceCell(row, col, None if value is None else str(value), clean, None, None, "text", formula)


def read_xls(path: Path, lang: str = "hy") -> list[SourceSheet]:
    workbook = xlrd.open_workbook(path, on_demand=True, formatting_info=True)
    result = []
    for index, name in enumerate(workbook.sheet_names()):
        sheet = workbook.sheet_by_index(index)
        cells = []
        for row in range(sheet.nrows):
            for col in range(sheet.ncols):
                cell = sheet.cell(row, col)
                if cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                    continue
                value = cell.value
                if cell.ctype == xlrd.XL_CELL_DATE:
                    value = datetime(*xlrd.xldate.xldate_as_tuple(value, workbook.datemode)).isoformat()
                elif cell.ctype == xlrd.XL_CELL_ERROR:
                    value = xlrd.error_text_from_code.get(value, str(value))
                cells.append(make_cell(row + 1, col + 1, value, lang=lang))
        merged = {(rlo + 1, rhi, clo + 1, chi) for rlo, rhi, clo, chi in sheet.merged_cells}
        result.append(SourceSheet(name, index, "visible", cells, merged))
        workbook.unload_sheet(index)
    return result


def read_xlsx(path: Path, lang: str = "hy") -> list[SourceSheet]:
    result = []
    with Workbook(path) as workbook:
        for index, (name, _, state) in enumerate(workbook.sheets):
            cells = [make_cell(cell.row, cell.col, cell.value, cell.formula, lang) for cell in workbook.iter_cells(name)]
            result.append(SourceSheet(name, index, state, cells, workbook.merged_cells(name)))
    return result


def read_spreadsheet_xml(path: Path, lang: str = "hy") -> list[SourceSheet]:
    root = etree.parse(str(path)).getroot()
    ns = {"ss": "urn:schemas-microsoft-com:office:spreadsheet"}
    result = []
    for sheet_index, table in enumerate(root.xpath("//ss:Worksheet/ss:Table", namespaces=ns)):
        sheet = table.getparent()
        name = sheet.get("{urn:schemas-microsoft-com:office:spreadsheet}Name") or f"Sheet{sheet_index + 1}"
        cells = []
        merged = set()
        row_num = 0
        for row in table.xpath("./ss:Row", namespaces=ns):
            row_index = row.get("{urn:schemas-microsoft-com:office:spreadsheet}Index")
            row_num = int(row_index) if row_index else row_num + 1
            col_num = 0
            for cell in row.xpath("./ss:Cell", namespaces=ns):
                col_index = cell.get("{urn:schemas-microsoft-com:office:spreadsheet}Index")
                col_num = int(col_index) if col_index else col_num + 1
                merge_across = int(cell.get("{urn:schemas-microsoft-com:office:spreadsheet}MergeAcross") or 0)
                merge_down = int(cell.get("{urn:schemas-microsoft-com:office:spreadsheet}MergeDown") or 0)
                if merge_across or merge_down:
                    merged.add((row_num, row_num + merge_down, col_num, col_num + merge_across))
                data = cell.find("ss:Data", ns)
                if data is None:
                    continue
                raw = "".join(data.itertext())
                data_type = data.get("{urn:schemas-microsoft-com:office:spreadsheet}Type")
                value = float(raw) if data_type == "Number" else raw
                formula = cell.get("{urn:schemas-microsoft-com:office:spreadsheet}Formula")
                cells.append(make_cell(row_num, col_num, value, formula, lang))
        result.append(SourceSheet(name, sheet_index, "visible", cells, merged))
    return result


def read_workbook(path: Path, detected_format: str, lang: str = "hy") -> list[SourceSheet]:
    if detected_format == "ole":
        return read_xls(path, lang)
    if detected_format == "zip":
        return read_xlsx(path, lang)
    if detected_format == "xml":
        return read_spreadsheet_xml(path, lang)
    raise ValueError(f"Unsupported workbook format: {detected_format}")
