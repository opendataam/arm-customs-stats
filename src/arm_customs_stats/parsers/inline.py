from __future__ import annotations

import re

from lxml import html

from ..translations import MONTH_ALIASES, MONTHS, norm
from .context import parse_integer, parse_number

_QUARTER = re.compile(r"([1-4])(?:-ին|-րդ)\s*եռամսյակ", re.IGNORECASE)
_YEAR_CELL = re.compile(r"(?:19|20)\d\dթ[.․]?", re.IGNORECASE)


def rows(markup: str) -> list[list[str]]:
    root = html.fromstring(markup)
    result = []
    for row in root.xpath("//table//tr"):
        values = [re.sub(r"\s+", " ", cell.text_content().replace("\xa0", " ")).strip() for cell in row.xpath("./th|./td")]
        if any(values):
            result.append(values)
    return result


def parse_quarterly(item: dict, publication_year: int | None, audit: list[dict] | None = None) -> list[dict]:
    result = []
    year = publication_year
    for row_num, row in enumerate(rows(item["desc_hy"]), 1):
        joined = " ".join(row)
        year_match = re.search(r"(?:19|20)\d\d", joined)
        if row and _YEAR_CELL.fullmatch(row[0]) and year_match:
            year = int(year_match.group())
        quarter_match = _QUARTER.search(joined)
        if not quarter_match:
            continue
        quarter = int(quarter_match.group(1))
        audit_row = {"type_id": item["type_id"], "item_id": item["id"], "source_row": row_num, "year": year, "quarter": quarter, "raw_values": joined}
        values = [value for value in row if not _YEAR_CELL.fullmatch(value) and not _QUARTER.search(value)]
        if year is None:
            audit_row.update(status="FAIL", reason="year was not determined")
        elif len(values) != 2:
            audit_row.update(status="FAIL", reason=f"expected two values, found {len(values)}")
        elif item["type_id"] == 10:
            shares = [parse_number(value) for value in values]
            if any(parsed is None for parsed in shares):
                audit_row.update(status="FAIL", reason="invalid declaration percentage")
            else:
                for method, parsed in zip(("self_declaration", "customs_broker"), shares):
                    result.append({"item_id": item["id"], "source_row": row_num, "year": year, "quarter": quarter, "method": method, "share_pct": parsed[0]})
                audit_row.update(status="OK", reason=None)
        elif item["type_id"] == 11:
            cases = parse_integer(values[0])
            share = parse_number(values[1])
            if cases is None or share is None:
                audit_row.update(status="FAIL", reason="invalid inspection count or share")
            else:
                result.append({"item_id": item["id"], "source_row": row_num, "year": year, "quarter": quarter, "inspection_cases": cases, "share_pct": share[0]})
                audit_row.update(status="OK", reason=None)
        else:
            audit_row.update(status="FAIL", reason=f"unsupported quarterly type {item['type_id']}")
        if audit is not None:
            audit.append(audit_row)
    return result


def parse_notes(item: dict, publication_year: int | None, translator, audit: list[dict] | None = None) -> list[dict]:
    month_by_name = {norm(key): index for index, key in enumerate(MONTHS, 1)}
    month_aliases = {norm(key): norm(value) for key, value in MONTH_ALIASES.items()}
    result = []
    for row_num, row in enumerate(rows(item["desc_hy"]), 1):
        audit_row = {"type_id": item["type_id"], "item_id": item["id"], "source_row": row_num, "year": publication_year, "quarter": None, "raw_values": " ".join(row)}
        if len(row) < 2:
            audit_row.update(status="FAIL", reason="expected month and note")
        else:
            month_name = month_aliases.get(norm(row[0]), norm(row[0]))
            month = month_by_name.get(month_name)
            if not month:
                audit_row.update(status="FAIL", reason="month was not determined")
            elif not row[1]:
                audit_row.update(status="FAIL", reason="note is empty")
            else:
                note = row[1]
                hy, ru, en, _ = translator.translate(note, "hy")
                result.append({"item_id": item["id"], "year": publication_year, "month": month, "note_hy": hy or note, "note_ru": ru, "note_en": en})
                audit_row.update(status="OK", reason=None)
        if audit is not None:
            audit.append(audit_row)
    return result
