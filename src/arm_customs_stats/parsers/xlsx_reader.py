from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

from lxml import etree

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
}
_M = f"{{{NS['m']}}}"
_REF_RE = re.compile(r"([A-Z]+)(\d+)")


@dataclass(frozen=True)
class Cell:
    row: int
    col: int
    value: object
    formula: str | None = None


def col_to_index(letters: str) -> int:
    result = 0
    for char in letters:
        result = result * 26 + ord(char) - 64
    return result


def index_to_col(number: int) -> str:
    result = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        result = chr(65 + remainder) + result
    return result


class Workbook:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._zip = zipfile.ZipFile(self.path)
        self.shared = self._load_shared()
        self.sheets = self._load_sheets()

    def close(self) -> None:
        self._zip.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _load_shared(self) -> list[str]:
        try:
            root = etree.fromstring(self._zip.read("xl/sharedStrings.xml"))
        except KeyError:
            return []
        return ["".join(node.itertext()) for node in root.findall("m:si", NS)]

    def _load_sheets(self) -> list[tuple[str, str, str]]:
        workbook = etree.fromstring(self._zip.read("xl/workbook.xml"))
        relationships = etree.fromstring(self._zip.read("xl/_rels/workbook.xml.rels"))
        targets = {r.get("Id"): r.get("Target") for r in relationships.findall("pr:Relationship", NS)}
        result = []
        for sheet in workbook.find("m:sheets", NS).findall("m:sheet", NS):
            target = targets[sheet.get(f"{{{NS['r']}}}id")].lstrip("/")
            if not target.startswith("xl/"):
                target = "xl/" + target
            result.append((sheet.get("name"), target, sheet.get("state") or "visible"))
        return result

    def iter_cells(self, sheet_name: str):
        target = next(target for name, target, _ in self.sheets if name == sheet_name)
        with self._zip.open(target) as stream:
            for _, row in etree.iterparse(stream, tag=_M + "row"):
                for node in row.iterfind(_M + "c"):
                    cell = self._cell(node)
                    if cell is not None:
                        yield cell
                row.clear()
                parent = row.getparent()
                while row.getprevious() is not None:
                    del parent[0]

    def _cell(self, node) -> Cell | None:
        cell_type = node.get("t")
        value_node = node.find(_M + "v")
        formula_node = node.find(_M + "f")
        formula = formula_node.text if formula_node is not None and formula_node.text else None
        if cell_type == "s" and value_node is not None:
            value = self.shared[int(value_node.text)]
        elif cell_type == "inlineStr":
            inline = node.find(_M + "is")
            value = "".join(inline.itertext()) if inline is not None else None
        elif cell_type in ("str", "e"):
            value = value_node.text if value_node is not None else None
        elif cell_type == "b":
            value = bool(int(value_node.text)) if value_node is not None else None
        else:
            value = float(value_node.text) if value_node is not None and value_node.text not in (None, "") else None
        if value is None and not formula:
            return None
        match = _REF_RE.match(node.get("r"))
        return Cell(int(match.group(2)), col_to_index(match.group(1)), value, formula)
