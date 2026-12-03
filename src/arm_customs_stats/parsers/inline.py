from __future__ import annotations

import re

from lxml import html

from ..translations import MONTHS, norm
from .context import parse_number

_QUARTER = re.compile(r"([1-4])(?:-ին|-րդ|-րդ)\s*եռամսյակ", re.IGNORECASE)


def rows(markup: str) -> list[list[str]]:
    root = html.fromstring(markup)
    result = []
    for row in root.xpath("//table//tr"):
        values = [re.sub(r"\s+", " ", cell.text_content().replace("\xa0", " ")).strip() for cell in row.xpath("./th|./td")]
        if any(values):
            result.append(values)
    return result


def parse_quarterly(item: dict, publication_year: int | None) -> list[dict]:
    result = []
    year = publication_year
    for row_num, row in enumerate(rows(item["desc_hy"]), 1):
        joined = " ".join(row)
        year_match = re.search(r"(?:19|20)\d\d", joined)
        if row and re.fullmatch(r"(?:19|20)\d\dթ\.?", row[0]) and year_match:
            year = int(year_match.group())
        quarter_match = _QUARTER.search(joined)
        if not quarter_match or year is None:
            continue
        quarter = int(quarter_match.group(1))
        numeric = []
        for value in row:
            parsed = parse_number(value)
            if parsed and not re.fullmatch(r"(?:19|20)\d\dթ\.?", value) and not _QUARTER.search(value):
                numeric.append((parsed[0], value.endswith("%")))
        if item["type_id"] == 10 and len(numeric) >= 2:
            for method, (value, _) in zip(("self_declaration", "customs_broker"), numeric[-2:]):
                result.append({"item_id": item["id"], "source_row": row_num, "year": year, "quarter": quarter, "method": method, "share_pct": value})
        elif item["type_id"] == 11 and len(numeric) >= 2:
            cases, share = numeric[-2:]
            result.append({"item_id": item["id"], "source_row": row_num, "year": year, "quarter": quarter, "inspection_cases": int(cases[0]), "share_pct": share[0]})
    return result


def parse_notes(item: dict, publication_year: int | None, translator) -> list[dict]:
    month_by_name = {norm(key): index for index, key in enumerate(MONTHS, 1)}
    result = []
    for row in rows(item["desc_hy"]):
        if len(row) < 2:
            continue
        month = month_by_name.get(norm(row[0]))
        if month:
            note = row[1]
            hy, ru, en, _ = translator.translate(note, "hy")
            result.append({"item_id": item["id"], "year": publication_year, "month": month, "note_hy": hy or note, "note_ru": ru, "note_en": en})
    return result
