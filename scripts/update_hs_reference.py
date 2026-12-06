from __future__ import annotations

import csv
import re
from itertools import groupby
from pathlib import Path
from urllib.parse import unquote, urljoin

import pdfplumber
from lxml import html

from arm_customs_stats import config
from arm_customs_stats.http import Client
from arm_customs_stats.utils import read_json, sha256_file, utc_now, write_json

SOURCE_PAGE = "https://eec.eaeunion.org/comission/department/catr/ett/"
CACHE_DIR = config.RAW_DIR / "reference" / "eec_tnved"
MANIFEST_PATH = config.DATA_DIR / "reference" / "eec_tnved_manifest.json"
HS_PATH = config.DATA_DIR / "reference" / "dim_hs.csv"
SECTION_PATH = config.DATA_DIR / "reference" / "dim_hs_section.csv"
CHAPTER_93 = {
    "93": ("Arms and ammunition; parts and accessories thereof", "Զենք և զինամթերք; դրանց մասեր և պարագաներ"),
    "9301": ("Military weapons other than revolvers, pistols and arms of heading 9307", "Զենք մարտական տիպի, ոչ հրացան, ատրճանակ և 9307 դիրքի զենք"),
    "9302": ("Revolvers and pistols other than those of heading 9303 or 9304", "Ատրճանակներ և ռևոլվերներ"),
    "9303": ("Other firearms and similar devices operating by an explosive charge", "Հրազենային այլ զենք և նման սարքեր"),
    "9304": ("Other arms other than those specified in heading 9307", "Այլ զենք"),
    "9305": ("Parts and accessories of articles of headings 9301–9304", "Մասեր և պարագաներ 9301-9304 դիրքերի արտադրատեսակների"),
    "9306": ("Bombs, grenades, torpedoes, mines, missiles and similar munitions of war and parts thereof; cartridges and other ammunition", "Ռումբ, հրթիռ և նման միջոց մարտական գործողության, դրանց մասեր; փամփուշտ, այլ զինամթերք"),
    "9307": ("Swords, cutlasses, bayonets, lances and similar arms and parts thereof", "Թուրեր, սուսերներ, սվիններ և նման զենք; դրանց մասեր և պահարաններ"),
}


def chapter_links() -> dict[str, str]:
    response = Client().get(SOURCE_PAGE)
    root = html.fromstring(response.content)
    result = {}
    for anchor in root.xpath("//a[@href]"):
        href = unquote(anchor.get("href"))
        match = re.search(r"(?:^|/)ru\.(\d{2})_", href)
        if match:
            result[match.group(1)] = urljoin(SOURCE_PAGE, href)
    if set(result) != {f"{chapter:02d}" for chapter in range(1, 98)} - {"77"}:
        raise RuntimeError(f"unexpected EEC chapter set: {sorted(result)}")
    return result


def clean_name(parts: list[str]) -> str:
    text = re.sub(r"\s+", " ", " ".join(parts)).strip()
    return re.sub(r"^(?:[–-]\s*)+", "", text).strip()


def parse_pdf(path: Path) -> dict[int, dict[str, str]]:
    records: dict[int, dict[str, str]] = {4: {}, 10: {}}
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            current_level = None
            current_code = None
            current_parts = []

            def finish():
                nonlocal current_level, current_code, current_parts
                if current_level and current_code and current_parts:
                    name = clean_name(current_parts)
                    if name:
                        records[current_level][current_code] = name
                current_level = None
                current_code = None
                current_parts = []

            words = page.extract_words(x_tolerance=1, y_tolerance=2)
            for _, group in groupby(words, key=lambda word: round(word["top"], 1)):
                line = list(group)
                code_text = " ".join(word["text"] for word in line if word["x0"] < 180)
                description = " ".join(word["text"] for word in line if 180 <= word["x0"] < 400)
                outside = [word for word in line if word["x0"] < 180 or word["x0"] >= 400]
                digits = code_text.replace(" ", "")
                if re.fullmatch(r"\d{4} \d{2} \d{3} \d", code_text):
                    finish()
                    current_level, current_code, current_parts = 10, digits, [description]
                elif re.fullmatch(r"\d{4}", code_text):
                    finish()
                    current_level, current_code, current_parts = 4, digits, [description]
                elif digits.isdigit() and len(digits) >= 4:
                    finish()
                elif current_level and description and not outside:
                    description_x = min((word["x0"] for word in line if 180 <= word["x0"] < 400), default=400)
                    if description_x < 200 and description.lstrip().startswith(("–", "-")):
                        finish()
                    else:
                        current_parts.append(description)
                elif outside:
                    finish()
            finish()
    return records


def download_references(client: Client, links: dict[str, str], previous: dict) -> list[dict]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    old_files = {row["chapter"]: row for row in previous.get("files", [])}
    result = []
    for chapter, url in sorted(links.items()):
        path = CACHE_DIR / f"ru.{chapter}.pdf"
        old = old_files.get(chapter, {})
        cached = path.exists() and path.read_bytes()[:4] == b"%PDF"
        if old:
            cached = cached and old.get("url") == url and old.get("sha256") == sha256_file(path)
        if not cached:
            temporary = path.with_suffix(".part")
            temporary.unlink(missing_ok=True)
            try:
                response = client.get(url)
                temporary.write_bytes(response.content)
                if not temporary.read_bytes().startswith(b"%PDF"):
                    raise ValueError(f"expected PDF for chapter {chapter}")
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)
        names = parse_pdf(path)
        result.append({
            "chapter": chapter,
            "url": url,
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
            "hs4_names": len(names[4]),
            "hs10_names": len(names[10]),
            "names": names,
        })
    return result


def read_csv(path: Path) -> tuple[list[dict], list[str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader), reader.fieldnames


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def update() -> dict:
    previous = read_json(MANIFEST_PATH, {})
    files = download_references(Client(), chapter_links(), previous)
    hs_rows, columns = read_csv(HS_PATH)
    section_rows, section_columns = read_csv(SECTION_PATH)
    by_code = {row["hs_code"]: row for row in hs_rows}
    chapter_section = {row["hs_code"]: row["section"] for row in hs_rows if row["level"] == "2"}
    chapter_section["93"] = "XIX"
    parsed10 = {}
    parsed4 = {}
    for file in files:
        names = file.pop("names")
        parsed10.update(names[10])
        parsed4.update(names[4])

    for code, name_ru in parsed4.items():
        row = by_code.setdefault(code, {"hs_code": code, "level": "4", "parent_code": code[:2], "section": chapter_section.get(code[:2], ""), "name_en": "", "name_hy": "", "name_ru": ""})
        row["name_ru"] = name_ru
        if code in CHAPTER_93:
            row["name_en"], row["name_hy"] = CHAPTER_93[code]
    for code, name_ru in parsed10.items():
        row = by_code.setdefault(code, {"hs_code": code, "level": "10", "parent_code": code[:4], "section": chapter_section.get(code[:2], ""), "name_en": "", "name_hy": "", "name_ru": ""})
        row["name_ru"] = name_ru
        parent_code = code[:4]
        if parent_code not in by_code:
            by_code[parent_code] = {"hs_code": parent_code, "level": "4", "parent_code": parent_code[:2], "section": chapter_section.get(parent_code[:2], ""), "name_en": "", "name_hy": "", "name_ru": parsed4.get(parent_code, "")}
        if parent_code in CHAPTER_93:
            by_code[parent_code]["name_en"], by_code[parent_code]["name_hy"] = CHAPTER_93[parent_code]
            if not by_code[parent_code]["name_ru"]:
                by_code[parent_code]["name_ru"] = parsed10.get(parent_code + "000000", parsed4.get(parent_code, ""))
    if "93" in by_code:
        by_code["93"]["section"] = "XIX"
        by_code["93"]["name_en"], by_code["93"]["name_hy"] = CHAPTER_93["93"]
    else:
        by_code["93"] = {"hs_code": "93", "level": "2", "parent_code": "", "section": "XIX", "name_en": CHAPTER_93["93"][0], "name_hy": CHAPTER_93["93"][1], "name_ru": "Оружие и боеприпасы; их части и принадлежности"}

    existing10 = {row["hs_code"] for row in hs_rows if row["level"] == "10"}
    historical_without_current_name = sorted(existing10 - set(parsed10))
    rows = sorted(by_code.values(), key=lambda row: (int(row["level"]), row["hs_code"]))
    write_csv(HS_PATH, rows, columns)
    for row in section_rows:
        if row["section"] == "XIX":
            row["name_en"], row["name_hy"] = CHAPTER_93["93"]
    write_csv(SECTION_PATH, section_rows, section_columns)
    manifest = {
        "source_page": SOURCE_PAGE,
        "fetched_at": utc_now(),
        "files": files,
        "counts": {
            "hs4_russian_names": len(parsed4),
            "hs10_russian_names": len(parsed10),
            "reference_rows": len(rows),
            "existing_hs10_without_current_official_name": len(historical_without_current_name),
        },
        "existing_hs10_without_current_official_name": historical_without_current_name,
        "english_armenian_policy": "No official full EEC HS10 English/Armenian list was published at the language URLs; v_observation explicitly falls back to the HS4 parent name and records hs_name_*_level.",
    }
    write_json(MANIFEST_PATH, manifest)
    return manifest


if __name__ == "__main__":
    result = update()
    print(result["counts"])
