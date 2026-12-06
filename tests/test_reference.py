from pathlib import Path

import pytest

from scripts.update_hs_reference import parse_pdf

CACHE = Path(__file__).resolve().parents[1] / "data" / "raw" / "reference" / "eec_tnved"


@pytest.mark.skipif(not (CACHE / "ru.01.pdf").exists(), reason="EEC reference PDF is not downloaded")
def test_eec_pdf_parser_extracts_names_without_units():
    names = parse_pdf(CACHE / "ru.01.pdf")

    assert names[4]["0101"] == "Лошади, ослы, мулы и лошаки живые:"
    assert names[10]["0101210000"] == "чистопородные племенные животные"
    assert names[10]["0101300000"] == "ослы"
    assert all("шт 0" not in name for name in names[10].values())


@pytest.mark.skipif(not (CACHE / "ru.93.pdf").exists(), reason="EEC chapter 93 PDF is not downloaded")
def test_eec_pdf_parser_includes_chapter_93():
    names = parse_pdf(CACHE / "ru.93.pdf")

    assert names[4]["9301"].startswith("Оружие военного образца")
    assert names[10]["9301100000"].startswith("оружие артиллерийское")
