from __future__ import annotations

import re

from .excel import SourceSheet

_NUMERIC = re.compile(r"^[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)%?$")


def parse_number(value: str | None) -> tuple[float, str | None] | None:
    text = (value or "").strip().replace("\xa0", "").replace(" ", "")
    if not text or not _NUMERIC.fullmatch(text):
        return None
    unit = "percent" if text.endswith("%") else None
    text = text.rstrip("%").replace(",", ".")
    try:
        return float(text), unit
    except ValueError:
        return None


def _display(cell) -> str | None:
    if cell.text_clean:
        return cell.text_clean
    if cell.value_number is not None:
        value = cell.value_number
        return str(int(value)) if value.is_integer() else str(value)
    if cell.value_bool is not None:
        return str(cell.value_bool)
    return None


def _numeric(cell):
    if cell.value_number is not None:
        return cell.value_number, None
    if cell.cell_type == "text":
        return parse_number(cell.text_clean)
    return None


def _is_year(value: float) -> bool:
    return value.is_integer() and 1900 <= value <= 2100


def extract_observations(sheet: SourceSheet, register_label, register_context) -> list[dict]:
    cells = {(c.row, c.col): c for c in sheet.cells}
    by_row: dict[int, list] = {}
    for cell in sheet.cells:
        by_row.setdefault(cell.row, []).append(cell)
    numeric_by_row = {r: [(c, _numeric(c)) for c in row if _numeric(c) is not None] for r, row in by_row.items()}
    first_data_row = None
    for row_num in sorted(numeric_by_row):
        numeric = numeric_by_row[row_num]
        if not numeric:
            continue
        values = [pair[1][0] for pair in numeric]
        next_numeric = numeric_by_row.get(row_num + 1, [])
        next_text = any(c.text_clean for c in by_row.get(row_num + 1, []))
        if row_num <= 15 and len(values) >= 3 and all(v.is_integer() and 0 <= v < 100 for v in values) and next_text and not next_numeric:
            continue
        if len(numeric) >= 2 or any(c.text_clean for c in by_row[row_num]):
            first_data_row = row_num
            break
    if first_data_row is None:
        numeric_rows = [r for r, values in numeric_by_row.items() if values]
        if not numeric_rows:
            return []
        first_data_row = numeric_rows[0]

    max_col = max((c.col for c in sheet.cells), default=0)
    header_rows = list(range(max(1, first_data_row - 4), first_data_row))
    header_grid: dict[int, list[str | None]] = {}
    for row_num in header_rows:
        row = [None] * (max_col + 1)
        for col in range(1, max_col + 1):
            cell = cells.get((row_num, col))
            if cell is not None:
                row[col] = _display(cell)
            elif row[col - 1] is not None:
                row[col] = row[col - 1]
        header_grid[row_num] = row
    nonempty_headers = [r for r in header_rows if any(header_grid[r][1:])][-3:]
    unit_candidates = []
    for row_num, row_cells in by_row.items():
        if row_num >= first_data_row:
            continue
        for cell in row_cells:
            text = cell.text_clean or ""
            if len(text) <= 120 and re.search(r"հազ|մլն|դոլար|դրամ|տոննա|տոկոս|доллар|драм|тонн|%|thousand|million|USD|AMD", text, re.IGNORECASE):
                unit_candidates.append(text)
    unit_hint = " | ".join(dict.fromkeys(unit_candidates)) or None

    column_cache: dict[int, list[str]] = {}

    def column_ids(col_num: int) -> list[str]:
        if col_num not in column_cache:
            ids = []
            for header_row in nonempty_headers:
                text = header_grid[header_row][col_num] if col_num < len(header_grid[header_row]) else None
                if text:
                    label_id = register_label(text)
                    if label_id and label_id not in ids:
                        ids.append(label_id)
            column_cache[col_num] = ids
        return column_cache[col_num]

    result = []
    parent_label_ids = []
    for row_num in sorted(by_row):
        if row_num < first_data_row:
            continue
        row = by_row[row_num]
        numeric = numeric_by_row.get(row_num, [])
        own_labels = [register_label(c.text_clean) for c in row if c.text_clean]
        own_labels = [x for x in own_labels if x]
        if not numeric:
            parent_label_ids = own_labels or []
            continue
        if not own_labels and not any(_display(c) for c in row):
            parent_label_ids = []
        row_label_ids = list(dict.fromkeys(parent_label_ids + own_labels))
        row_text = " ".join(register_label.text(label_id) for label_id in row_label_ids).casefold()
        row_year = next((int(parsed[0]) for cell, parsed in numeric if cell.col == 1 and _is_year(parsed[0]) and len(numeric) > 1), None)
        row_hs_code = None
        for cell, parsed in numeric:
            header_text = " ".join(register_label.text(label_id) for label_id in column_ids(cell.col)).casefold()
            if cell.col <= 3 and ("կոդ" in header_text or "ծածկագիր" in header_text or "code" in header_text or "код" in header_text):
                raw_code = _display(cell) or ""
                if re.fullmatch(r"\d{2,10}", raw_code.strip()):
                    row_hs_code = raw_code.strip()
        for cell, parsed in numeric:
            value, numeric_unit = parsed
            column_label_ids = column_ids(cell.col)
            column_text = " ".join(register_label.text(label_id) for label_id in column_label_ids).casefold()
            if cell.col <= 3 and re.search(r"(?:^|\s)(?:n|№)(?:$|\s)|կոդ|ծածկագիր|code|код", column_text):
                continue
            if re.search(r"ամսաթիվ|дата|date|հվհհ|инн|նկարագիր|описание|description|կազմակերպության անուն|организац", column_text):
                continue
            if cell.col == 1 and _is_year(value) and len(numeric) > 1:
                continue
            combined = row_text + " " + column_text
            years = re.findall(r"(?:19|20)\d\d", column_text) or re.findall(r"(?:19|20)\d\d", row_text)
            year = int(years[-1]) if years else row_year
            if re.search(r"արտահան|արտ\.|экспорт", combined):
                flow = "export"
            elif re.search(r"ներմուծ|ներ\.|импорт|импрот", combined):
                flow = "import"
            elif "փոխադարձ" in combined:
                flow = "mutual"
            elif "ընդամենը" in combined:
                flow = "total"
            else:
                flow = None
            effective_unit = numeric_unit or unit_hint or ""
            if "ներմուծողների քանակ" in combined:
                measure = "importer_count"
            elif "%" in combined or "տեսակարար" in combined or numeric_unit == "percent":
                measure = "share"
            elif "արժեք" in combined or "стоим" in combined or re.search(r"դոլար|դրամ|доллар|драм", effective_unit):
                measure = "value"
            elif "քաշ" in combined or "вес" in combined or re.search(r"տոննա|тонн", effective_unit):
                measure = "weight"
            elif "քանակ" in combined or "колич" in combined:
                measure = "quantity"
            else:
                measure = None
            result.append({
                "row_num": row_num,
                "col_num": cell.col,
                "row_context_id": register_context(row_label_ids),
                "column_context_id": register_context(column_label_ids),
                "year": year,
                "flow": flow,
                "measure": measure,
                "hs_code": row_hs_code,
                "value_number": value,
                "unit_hint": numeric_unit or unit_hint,
            })
    return result
