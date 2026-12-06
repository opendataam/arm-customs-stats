from __future__ import annotations

import re

from .excel import SourceSheet

_NUMERIC = re.compile(r"^[+-]?(?:\d+(?:[.,․]\d+)?|[.,․]\d+)%?$")
_GROUPED_NUMBER = re.compile(r"^[+-]?\d{1,3}(?: \d{3})+(?:[.,․]\d+)?%?$")
_YEAR_RE = r"(?<!\d)(?:19|20)\d\d(?!\d)"
_CODE_HEADER_RE = re.compile(r"կոդ|ծածկագիր|code|код", re.IGNORECASE)
_IDENTIFIER_HEADER_RE = re.compile(r"(?:^|\s)(?:n|№)(?:$|\s)|կոդ|ծածկագիր|code|код", re.IGNORECASE)
_EXCLUDED_HEADER_RE = re.compile(r"ամսաթիվ|дата|date|հվհհ|инн|նկարագիր|описание|description|կազմակերպության անուն|организац", re.IGNORECASE)
_VALUE_RE = re.compile(r"արժեք|стоим|value", re.IGNORECASE)
_CURRENCY_RE = re.compile(r"դոլար|դրամ|доллар|драм|USD|AMD", re.IGNORECASE)
_WEIGHT_RE = re.compile(r"քաշ|вес|weight|տոննա|կգ|тонн|kg|кг", re.IGNORECASE)
_QUANTITY_RE = re.compile(r"քանակ|колич|quantity|(?<![\w])հատ(?![\w])|штук|units?|pieces?|լիտր|литр|litres?|զույգ|пары|pairs?", re.IGNORECASE)
_UNIT_RE = re.compile(
    r"(?<![\w])(?:հազ(?:ար)?\.?|մլն\.?|դոլար|դրամ|տոննա|կգ|հատ|լիտր|զույգ|տոկոս|"
    r"доллар[а-я]*|драм[а-я]*|тонн[аы]?|кг|штук|литр[а]?|пар|тыс\.?|млн\.?|тысяч[а-я]*|миллион[а-я]*|"
    r"thousand|million|USD|AMD|kg|tonnes?|units?|pieces?|pairs?|litres?)(?![\w])|%",
    re.IGNORECASE,
)


def parse_number(value: str | None) -> tuple[float, str | None] | None:
    text = (value or "").strip().replace("\xa0", " ")
    text = re.sub(r"[\t\r\n ]+", " ", text)
    text = re.sub(r"\s+%$", "%", text)
    if not text:
        return None
    if " " in text:
        if not _GROUPED_NUMBER.fullmatch(text):
            return None
        text = text.replace(" ", "")
    if not _NUMERIC.fullmatch(text):
        return None
    unit = "percent" if text.endswith("%") else None
    text = text.rstrip("%").replace("․", ".").replace(",", ".")
    try:
        return float(text), unit
    except ValueError:
        return None


def parse_integer(value: str | None) -> int | None:
    text = (value or "").strip().replace("\xa0", " ")
    if re.fullmatch(r"\d+", text):
        return int(text)
    if re.fullmatch(r"\d{1,3}(?:[ ,]\d{3})+", text):
        return int(re.sub(r"[ ,]", "", text))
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


def _flow(text: str) -> str | None:
    text = text.casefold()
    if re.search(r"արտահան|արտ\.|экспорт", text):
        return "export"
    if re.search(r"ներմուծ|ներ\.|импорт|импрот", text):
        return "import"
    if "փոխադարձ" in text:
        return "mutual"
    if "ընդամենը" in text:
        return "total"
    return None


def _sheet_flow(text: str) -> str | None:
    flows = {_flow(part) for part in re.split(r"[\n|]", text)}
    flows.discard(None)
    directional = flows - {"total"}
    if len(directional) == 1:
        return next(iter(directional))
    return "total" if not directional and "total" in flows else None


def _unit_family(text: str | None) -> str | None:
    if not text:
        return None
    text = text.casefold()
    if "%" in text or "տոկոս" in text:
        return "share"
    if re.search(r"տոննա|կգ|тонн|\bkg\b|\bкг\b", text):
        return "weight"
    if re.search(r"դոլար|դրամ|доллар|драм|USD|AMD", text, re.IGNORECASE):
        return "value"
    if re.search(r"(?<![\w])հատ(?![\w])|լիտր|զույգ|штук|литр|пар|\bunits?\b|\bpieces?\b|\bpairs?\b|\blitres?\b", text):
        return "quantity"
    return None


def _is_unit_text(text: str) -> bool:
    return len(text) <= 120 and bool(_UNIT_RE.search(text))


def _normalized(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def _unit_in_text(unit: str, text: str) -> bool:
    normalized = _normalized(unit)
    if len(normalized) <= 2:
        return normalized in text
    return bool(re.search(r"(?<![\w])" + re.escape(normalized) + r"(?![\w])", text))


def _merged_by_anchor(sheet: SourceSheet) -> dict[tuple[int, int], tuple[int, int, int, int]]:
    return {(row_start, col_start): (row_start, row_end, col_start, col_end) for row_start, row_end, col_start, col_end in sheet.merged_cells}


def _header_rows(sheet: SourceSheet, by_row: dict[int, list], first_data_row: int) -> list[int]:
    merged = _merged_by_anchor(sheet)
    candidates = []
    for row_num, row in by_row.items():
        if row_num >= first_data_row:
            continue
        displayed = [(cell.col, _display(cell)) for cell in row if _display(cell)]
        multi_column = len({col for col, _ in displayed}) >= 2
        only_unit_labels = bool(displayed) and all(text and _is_unit_text(text) and not re.search(_YEAR_RE, text) for _, text in displayed)
        merged_header = not only_unit_labels and any(
            anchor_row == row_num and range_row_start == range_row_end and anchor_col > 1 and col_end > col_start
            for (anchor_row, anchor_col), (range_row_start, range_row_end, col_start, col_end) in merged.items()
        )
        period_continuation = any(
            col > 1 and text and re.search(r"\d{2}[.․]\d{2}[.․]\d{4}", text)
            for col, text in displayed
        )
        if multi_column or merged_header or period_continuation:
            candidates.append(row_num)
    if not candidates:
        return []
    selected = [candidates[-1]]
    for row_num in reversed(candidates[:-1]):
        if selected[0] - row_num > 2:
            break
        selected.insert(0, row_num)
    return selected


def _identifier_columns(by_row: dict[int, list], first_data_row: int, column_texts: dict[int, str]) -> tuple[set[int], set[int]]:
    explicit = {col for col, text in column_texts.items() if col <= 3 and _CODE_HEADER_RE.search(text)}
    identifier_explicit = {col for col, text in column_texts.items() if col <= 3 and _IDENTIFIER_HEADER_RE.search(text)}
    excluded = {col for col, text in column_texts.items() if col <= 3 and _EXCLUDED_HEADER_RE.search(text)}
    inferred = set()
    for col in range(1, 4):
        if col in explicit or col in excluded:
            continue
        values = []
        text_neighbors = 0
        for row_num, row in by_row.items():
            if row_num < first_data_row:
                continue
            cell = next((candidate for candidate in row if candidate.col == col and _numeric(candidate) is not None), None)
            if cell is None:
                continue
            raw = (_display(cell) or "").strip()
            if not re.fullmatch(r"\d{2,10}", raw):
                continue
            value = _numeric(cell)[0]
            if not value.is_integer():
                continue
            values.append(int(value))
            if any(other.col > col and other.col <= 3 and other.text_clean and _numeric(other) is None for other in row):
                text_neighbors += 1
        if len(values) < 3 or text_neighbors / len(values) < 0.8:
            continue
        if all(1900 <= value <= 2100 for value in values):
            continue
        inferred.add(col)
    return explicit, inferred | identifier_explicit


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
    header_rows = _header_rows(sheet, by_row, first_data_row)
    merged = _merged_by_anchor(sheet)
    header_grid: dict[int, list[str | None]] = {}
    for row_num in header_rows:
        row = [None] * (max_col + 1)
        source = by_row[row_num]
        displayed_count = sum(_display(cell) is not None for cell in source)
        for col in range(1, max_col + 1):
            cell = cells.get((row_num, col))
            if cell is not None:
                row[col] = _display(cell)
                continue
            anchor = next(
                (
                    (anchor_row, anchor_col)
                    for (anchor_row, anchor_col), (range_row_start, range_row_end, col_start, col_end) in merged.items()
                    if anchor_row == row_num and range_row_start == row_num == range_row_end and col_start <= col <= col_end
                ),
                None,
            )
            if anchor is not None and anchor[1] < col:
                row[col] = _display(cells[(anchor[0], anchor[1])])
            elif displayed_count >= 2 and row[col - 1] is not None:
                row[col] = row[col - 1]
        header_grid[row_num] = row

    column_cache: dict[int, list[str]] = {}

    def column_ids(col_num: int) -> list[str]:
        if col_num not in column_cache:
            ids = []
            for header_row in header_rows:
                text = header_grid[header_row][col_num] if col_num < len(header_grid[header_row]) else None
                if text:
                    label_id = register_label(text)
                    if label_id and label_id not in ids:
                        ids.append(label_id)
            column_cache[col_num] = ids
        return column_cache[col_num]

    column_texts = {
        col: " ".join(register_label.text(label_id) for label_id in column_ids(col)).casefold()
        for col in range(1, max_col + 1)
    }
    explicit_code_columns, identifier_columns = _identifier_columns(by_row, first_data_row, column_texts)

    pre_data_text = "\n".join(cell.text_clean or "" for row_num, row in by_row.items() if row_num < first_data_row for cell in row)
    sheet_years = set(re.findall(_YEAR_RE, pre_data_text))
    sheet_year = int(next(iter(sheet_years))) if len(sheet_years) == 1 else None
    default_flow = _sheet_flow(pre_data_text)
    unit_candidates = []
    for row_num, row_cells in by_row.items():
        if row_num >= first_data_row:
            continue
        for cell in row_cells:
            text = cell.text_clean or ""
            if _is_unit_text(text):
                unit_candidates.append(text)
    unit_candidates = list(dict.fromkeys(unit_candidates))
    unit_owners = {
        unit: [col for col, text in column_texts.items() if _unit_in_text(unit, text)]
        for unit in unit_candidates
    }
    global_units = [unit for unit, owners in unit_owners.items() if not owners]

    parent_label_ids = []
    last_header_row = max(header_rows, default=0)
    leading_sections = [
        row_num for row_num, row in by_row.items()
        if last_header_row < row_num < first_data_row and not numeric_by_row.get(row_num)
        and any(cell.col == 1 and cell.text_clean for cell in row)
    ]
    if leading_sections:
        parent_label_ids = [register_label(cell.text_clean) for cell in by_row[leading_sections[-1]] if cell.text_clean]
        parent_label_ids = [label_id for label_id in parent_label_ids if label_id]

    result = []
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
        row_label_ids = list(dict.fromkeys(parent_label_ids + own_labels))
        row_text = " ".join(register_label.text(label_id) for label_id in row_label_ids).casefold()
        period_label_ids = []
        for cell in row:
            if not cell.text_clean:
                continue
            header_text = column_texts.get(cell.col, "")
            if not _EXCLUDED_HEADER_RE.search(header_text):
                period_label_ids.append(register_label(cell.text_clean))
        row_period_text = " ".join(
            register_label.text(label_id)
            for label_id in parent_label_ids + period_label_ids
            if not re.fullmatch(r"\d{4}", register_label.text(label_id))
        )
        row_year = next(
            (
                int(parsed[0]) for cell, parsed in numeric
                if cell.col == 1 and cell.col not in identifier_columns and cell.cell_type == "number" and _is_year(parsed[0]) and len(numeric) > 1
            ),
            None,
        )
        row_hs_code = None
        code_columns = sorted(explicit_code_columns) or sorted(identifier_columns, reverse=True)
        for code_col in code_columns:
            cell = next((candidate for candidate in row if candidate.col == code_col and _numeric(candidate) is not None), None)
            if cell is None:
                continue
            raw_code = (_display(cell) or "").strip()
            if re.fullmatch(r"\d{2,10}", raw_code):
                row_hs_code = raw_code.zfill(4) if len(raw_code) == 3 else raw_code
                break
        row_unit_candidates = list(dict.fromkeys(
            cell.text_clean for cell in row
            if cell.col > 1 and cell.text_clean and _is_unit_text(cell.text_clean) and not re.search(_YEAR_RE, cell.text_clean)
        ))

        for cell, parsed in numeric:
            value, numeric_unit = parsed
            column_label_ids = column_ids(cell.col)
            column_text = column_texts.get(cell.col, "")
            if cell.col in identifier_columns:
                continue
            if _EXCLUDED_HEADER_RE.search(column_text):
                continue
            if cell.col == 1 and cell.col not in identifier_columns and _is_year(value) and len(numeric) > 1:
                continue
            combined = row_text + " " + column_text
            years = re.findall(_YEAR_RE, column_text) or re.findall(_YEAR_RE, row_period_text)
            year = int(years[-1]) if years else (row_year if row_year is not None else sheet_year)
            flow = _flow(combined)
            if (default_flow in ("export", "import", "mutual") and flow in (None, "total")) or flow is None:
                flow = default_flow

            owned_units = [unit for unit, owners in unit_owners.items() if cell.col in owners]
            applicable_units = owned_units or global_units
            row_unit_families = {_unit_family(unit) for unit in row_unit_candidates} - {None}
            applicable_families = {_unit_family(unit) for unit in applicable_units} - {None}
            measure = None
            if "ներմուծողների քանակ" in combined:
                measure = "importer_count"
            elif "%" in combined or "տեսակարար" in combined or numeric_unit == "percent":
                measure = "share"
            elif _WEIGHT_RE.search(column_text):
                measure = "weight"
            elif _QUANTITY_RE.search(column_text):
                measure = next(iter(row_unit_families)) if len(row_unit_families) == 1 else "quantity"
            elif _VALUE_RE.search(column_text):
                measure = "value"
            elif len(row_unit_families) == 1:
                measure = next(iter(row_unit_families))
            elif _VALUE_RE.search(combined) or _CURRENCY_RE.search(combined):
                measure = "value"
            elif _WEIGHT_RE.search(combined):
                measure = "weight"
            elif _QUANTITY_RE.search(combined):
                measure = "quantity"
            elif len(applicable_families) == 1:
                measure = next(iter(applicable_families))

            matching_units = applicable_units
            if measure in ("weight", "quantity"):
                row_matching = [unit for unit in row_unit_candidates if _unit_family(unit) == measure]
                column_matching = [unit for unit in owned_units if _unit_family(unit) == measure]
                global_matching = [unit for unit in global_units if _unit_family(unit) == measure]
                matching_units = row_matching or column_matching or global_matching
            elif measure == "value":
                matching_units = [unit for unit in applicable_units if _unit_family(unit) == "value"]
            elif measure == "share":
                matching_units = [unit for unit in applicable_units if _unit_family(unit) == "share"]
            unit_hint = numeric_unit or (matching_units[0] if len(matching_units) == 1 else None)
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
                "unit_hint": unit_hint,
            })
    return result
