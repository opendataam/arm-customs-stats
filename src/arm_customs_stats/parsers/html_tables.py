from __future__ import annotations

import re

from lxml import html


def clean_text(value: str | None) -> str | None:
    text = re.sub(r"\s+", " ", (value or "").replace("\xa0", " ")).strip()
    return text or None


def html_cells(markup: str) -> list[dict]:
    root = html.fromstring(markup)
    result = []
    for table_index, table in enumerate(root.xpath("//table"), 1):
        occupied: dict[tuple[int, int], dict] = {}
        for row_index, row in enumerate(table.xpath(".//tr"), 1):
            col_num = 1
            for cell in row.xpath("./th|./td"):
                while (row_index, col_num) in occupied:
                    col_num += 1
                text = clean_text(cell.text_content())
                rowspan = int(cell.get("rowspan") or 1)
                colspan = int(cell.get("colspan") or 1)
                record = {"table_index": table_index, "row_num": row_index, "col_num": col_num, "rowspan": rowspan, "colspan": colspan, "text": text}
                result.append(record)
                for r in range(row_index, row_index + rowspan):
                    for c in range(col_num, col_num + colspan):
                        if (r, c) != (row_index, col_num):
                            occupied[(r, c)] = record
                col_num += colspan
    return result
