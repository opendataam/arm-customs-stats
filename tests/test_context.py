from __future__ import annotations

from arm_customs_stats.parsers.context import _unit_family, _unit_in_text, extract_observations
from arm_customs_stats.parsers.excel import SourceSheet, make_cell


class Registry:
    def __init__(self):
        self.contexts = {}

    def __call__(self, text):
        return text if text else None

    def text(self, label_id):
        return label_id

    def context(self, label_ids):
        ids = tuple(dict.fromkeys(label_id for label_id in label_ids if label_id))
        if not ids:
            return None
        context_id = "\0".join(ids)
        self.contexts[context_id] = ids
        return context_id

    def context_text(self, context_id):
        return " | ".join(self.contexts[context_id])


def sheet(rows, merged_cells=()):
    cells = [make_cell(row, col, value) for (row, col), value in sorted(rows.items()) if value is not None]
    try:
        return SourceSheet("Sheet1", 0, "visible", cells, set(merged_cells))
    except TypeError:
        return SourceSheet("Sheet1", 0, "visible", cells)


def extract(rows, merged_cells=()):
    registry = Registry()
    observations = extract_observations(sheet(rows, merged_cells), registry, registry.context)
    return observations, registry


def only(observations, row, col):
    return next(observation for observation in observations if observation["row_num"] == row and observation["col_num"] == col)


def test_country_commodity_keeps_first_section_out_of_column_headers():
    observations, registry = extract({
        (2, 1): "ՀԱՅԱՍՏԱՆԻ ԱՐՏԱՔԻՆ ԱՌԵՎՏՈՒՐԸ",
        (4, 1): "ԱՐՏԱՀԱՆՈՒՄ",
        (5, 1): "(հազար ԱՄՆ դոլար)",
        (6, 1): "ԱՏԳ ԱԱ ծածկագիրը",
        (6, 2): "Չ/Մ",
        (6, 3): "2025թ.",
        (6, 5): "2026թ.",
        (7, 3): "Քանակ",
        (7, 4): "արժեք",
        (7, 5): "Քանակ",
        (7, 6): "արժեք",
        (8, 1): "Ալբանիա",
        (9, 1): "2402",
        (9, 2): "հազ.հատ",
        (9, 5): 20.0,
        (9, 6): 0.8,
        (10, 1): "ԸՆԴԱՄԵՆԸ",
        (10, 4): 0.0,
        (10, 6): 0.8,
        (12, 1): "Անգոլա",
        (13, 1): "2204",
        (13, 2): "լիտր",
        (13, 3): 126.0,
        (13, 4): 0.5,
    }, merged_cells=((6, 6, 3, 4), (6, 6, 5, 6)))

    assert {(row["row_num"], row["col_num"]) for row in observations} == {(9, 5), (9, 6), (10, 4), (10, 6), (13, 3), (13, 4)}
    first = only(observations, 9, 6)
    assert registry.context_text(first["row_context_id"]) == "Ալբանիա | 2402 | հազ.հատ"
    assert "Ալբանիա" not in registry.context_text(first["column_context_id"])
    assert first["year"] == 2026
    assert first["flow"] == "export"
    assert first["measure"] == "value"
    assert first["unit_hint"] == "(հազար ԱՄՆ դոլար)"
    assert only(observations, 9, 5)["measure"] == "quantity"
    assert only(observations, 9, 5)["unit_hint"] == "հազ.հատ"
    assert registry.context_text(only(observations, 10, 6)["row_context_id"]) == "Ալբանիա | ԸՆԴԱՄԵՆԸ"
    assert registry.context_text(only(observations, 13, 3)["row_context_id"]) == "Անգոլա | 2204 | լիտր"


def test_sheet_period_flow_and_row_units_survive_header_detection():
    observations, registry = extract({
        (2, 1): "ՌԱԶՄԱՎԱՐԱԿԱՆ ԱՊՐԱՆՔՆԵՐԻ ՆԵՐՄՈՒԾՄԱՆ ՎԻՃԱԿԱԳՐՈՒԹՅՈՒՆ",
        (3, 1): "2023թ. Տ Ա Ր Ի",
        (5, 6): "հազար ԱՄՆ դոլար",
        (6, 1): "ԱՏԳ ԱԱ ծածկագիրը",
        (6, 2): "Ապրանքի անվանումը",
        (6, 3): "Չափման միավորը",
        (6, 4): "ԵՏՄ անդամ պետություններ",
        (6, 6): "Այլ պետություններ",
        (7, 4): "քանակ",
        (7, 5): "արժեքը",
        (7, 6): "քանակ",
        (7, 7): "արժեքը",
        (8, 1): "0207",
        (8, 2): "Ընտանի թռչունների միս",
        (8, 3): "տոննա",
        (8, 4): 10238.8,
        (8, 5): 20387.1,
        (8, 6): 28723.4,
        (8, 7): 39425.0,
    }, merged_cells=((6, 6, 4, 5), (6, 6, 6, 7)))

    assert {(row["row_num"], row["col_num"]) for row in observations} == {(8, 4), (8, 5), (8, 6), (8, 7)}
    assert only(observations, 8, 4)["year"] == 2023
    assert only(observations, 8, 4)["flow"] == "import"
    assert only(observations, 8, 4)["hs_code"] == "0207"
    assert only(observations, 8, 4)["measure"] == "weight"
    assert only(observations, 8, 4)["unit_hint"] == "տոննա"
    assert only(observations, 8, 5)["measure"] == "value"
    assert only(observations, 8, 5)["unit_hint"] == "հազար ԱՄՆ դոլար"
    assert "2023թ" not in registry.context_text(only(observations, 8, 4)["column_context_id"])


def test_repeated_codes_without_explicit_code_header_are_not_facts():
    rows = {
        (2, 2): "2019թ. հոկտեմբեր ամսին ՀՀ ներմուծված որոշ ապրանքների վերաբերյալ",
        (5, 6): "մլն. դրամ",
        (7, 3): "Ապրանքի անվանում",
        (7, 4): "Քանակ (տոննա)",
        (7, 5): "Վիճակագրական արժեք",
        (7, 6): "Մաքսային մարմինների կողմից գանձված մլն. դրամ",
    }
    for row, code in enumerate(("1001", "1006", "1101", "1901"), 9):
        rows[(row, 1)] = code
        rows[(row, 3)] = "Ապրանք"
        rows[(row, 4)] = float(row)
        rows[(row, 5)] = float(row * 10)
        rows[(row, 6)] = float(row * 20)
    observations, _ = extract(rows)

    assert {(row["row_num"], row["col_num"]) for row in observations} == {(row, col) for row in range(9, 13) for col in (4, 5, 6)}
    assert all(row["col_num"] != 1 for row in observations)
    assert all(row["hs_code"] in {"1001", "1006", "1101", "1901"} for row in observations)
    assert all(row["measure"] == "weight" for row in observations if row["col_num"] == 4)
    assert all(row["unit_hint"] == "Քանակ (տոննա)" for row in observations if row["col_num"] == 4)
    assert all(row["measure"] == "value" for row in observations if row["col_num"] in (5, 6))
    assert all(row["year"] == 2019 for row in observations)


def test_numeric_hs_code_is_zero_padded_but_not_treated_as_year():
    rows = {
        (1, 1): "ԱՏԳ ԱԱ ծածկագիրը",
        (1, 2): "Ապրանք",
        (1, 3): "2010թ. արժեք",
        (2, 1): 901.0,
        (2, 2): "Սուրճ",
        (2, 3): 12.5,
        (3, 1): 104.0,
        (3, 2): "Ոչխար",
        (3, 3): 15.0,
        (4, 1): 207.0,
        (4, 2): "Թռչնի միս",
        (4, 3): 18.0,
    }
    observations, _ = extract(rows)

    assert all(row["col_num"] == 3 for row in observations)
    assert {row["hs_code"] for row in observations} == {"0901", "0104", "0207"}


def test_piece_unit_sets_quantity_and_unit_hint():
    observations, _ = extract({
        (2, 1): "2022թ. ներմուծված տրանսպորտային միջոցների քանակի վերաբերյալ",
        (3, 1): "Հատ",
        (4, 1): "Տրանսպորտային միջոցներ",
        (4, 3): "Ժամանակահատված",
        (5, 3): "16.04.2022-30.04.2022թթ.",
        (6, 1): "Ֆիզիկական անձանց կողմից",
        (6, 3): 192.0,
        (7, 1): "Իրավաբանական անձանց կողմից",
        (7, 3): 46.0,
        (8, 1): "Ընդամենը",
        (8, 3): 238.0,
    })

    assert len(observations) == 3
    assert all(row["measure"] == "quantity" for row in observations)
    assert all(row["unit_hint"] == "Հատ" for row in observations)
    assert all(row["year"] == 2022 for row in observations)


def test_localized_unit_spellings_and_word_boundaries():
    assert _unit_family("կգ") == "weight"
    assert _unit_family("(тыс. долларов США)") == "value"
    assert not _unit_in_text("Հատ", "Ժամանակահատված")
