from __future__ import annotations

import csv
import re
import unicodedata

from . import config
from .title_translations import translate_title

MONTHS = {
    "Հունվար": ("Январь", "January"), "Փետրվար": ("Февраль", "February"), "Մարտ": ("Март", "March"),
    "Ապրիլ": ("Апрель", "April"), "Մայիս": ("Май", "May"), "Հունիս": ("Июнь", "June"),
    "Հուլիս": ("Июль", "July"), "Օգոստոս": ("Август", "August"), "Սեպտեմբեր": ("Сентябрь", "September"),
    "Հոկտեմբեր": ("Октябрь", "October"), "Նոյեմբեր": ("Ноябрь", "November"), "Դեկտեմբեր": ("Декабрь", "December"),
}

MONTH_ALIASES = {"Դեկտեմեր": "Դեկտեմբեր"}
QUARTERS = {
    "1-ին եռամսյակ": ("1-й квартал", "1st quarter"), "2-րդ եռամսյակ": ("2-й квартал", "2nd quarter"),
    "3-րդ եռամսյակ": ("3-й квартал", "3rd quarter"), "4-րդ եռամսյակ": ("4-й квартал", "4th quarter"),
}


def norm(text: str | None) -> str:
    text = unicodedata.normalize("NFC", (text or "").replace("\xa0", " ")).strip().casefold().replace("եւ", "և").replace("եվ", "և")
    return re.sub(r"\s+", " ", text)


def loose_norm(text: str | None) -> str:
    return re.sub(r"\s+", " ", "".join(char if char.isalnum() else " " for char in norm(text))).strip()


def detect_lang(text: str) -> str:
    if re.search(r"[Ա-Ֆա-ֆ]", text):
        return "hy"
    if re.search(r"[Ѐ-ӿ]", text):
        return "ru"
    return "en"


class Translator:
    def __init__(self):
        self.curated: dict[str, tuple[str, str, str]] = {}
        path = config.DATA_DIR / "reference" / "labels.csv"
        if path.exists():
            with path.open(encoding="utf-8", newline="") as stream:
                for row in csv.DictReader(stream):
                    values = (row["text_hy"], row["text_ru"], row["text_en"])
                    for lang, value in zip(("hy", "ru", "en"), values):
                        if value:
                            self.curated[norm(value)] = values
        self.reference: dict[str, tuple[str, str, str]] = {}
        for filename, fields in (("dim_country.csv", ("name_hy", "name_ru", "name_en")), ("dim_hs.csv", ("name_hy", "name_ru", "name_en")), ("dim_hs_section.csv", ("name_hy", "name_ru", "name_en"))):
            path = config.DATA_DIR / "reference" / filename
            if not path.exists():
                continue
            with path.open(encoding="utf-8", newline="") as stream:
                for row in csv.DictReader(stream):
                    values = tuple(row.get(field) or None for field in fields)
                    for value in values:
                        if value and norm(value) not in self.reference:
                            self.reference[norm(value)] = values
        country_path = config.DATA_DIR / "reference" / "dim_country.csv"
        countries = {}
        with country_path.open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                countries[row["country_code"]] = (row.get("name_hy") or None, row.get("name_ru") or None, row.get("name_en") or None)
        alias_path = config.DATA_DIR / "reference" / "dim_country_alias.csv"
        if alias_path.exists():
            with alias_path.open(encoding="utf-8", newline="") as stream:
                for row in csv.DictReader(stream):
                    values = countries.get(row["country_code"])
                    if values and row.get("name"):
                        self.reference.setdefault(norm(row["name"]), values)
        self.months = {norm(key): value for key, value in MONTHS.items()}
        self.quarters = {norm(key): value for key, value in QUARTERS.items()}
        self.curated_loose = {}
        self.reference_loose = {}
        for key, values in self.curated.items():
            self.curated_loose.setdefault(loose_norm(key), values)
        for key, values in self.reference.items():
            self.reference_loose.setdefault(loose_norm(key), values)

    def translate(self, text: str, source_lang: str | None = None) -> tuple[str | None, str | None, str | None, str]:
        source_lang = source_lang or detect_lang(text)
        key = norm(text)
        if key in self.curated:
            hy, ru, en = self.curated[key]
            return hy, ru, en, "curated"
        if key in self.reference:
            hy, ru, en = self.reference[key]
            return hy, ru, en, "arm-ext-trade reference"
        loose_key = loose_norm(text)
        if loose_key in self.curated_loose:
            hy, ru, en = self.curated_loose[loose_key]
            return (text if source_lang == "hy" else hy), (text if source_lang == "ru" else ru), (text if source_lang == "en" else en), "curated normalized match"
        if loose_key in self.reference_loose:
            hy, ru, en = self.reference_loose[loose_key]
            return (text if source_lang == "hy" else hy), (text if source_lang == "ru" else ru), (text if source_lang == "en" else en), "arm-ext-trade normalized match"
        if not re.search(r"[^\W\d_]", text, re.UNICODE):
            return text, text, text, "language-neutral"
        if key in self.months:
            ru, en = self.months[key]
            return text, ru, en, "period dictionary"
        if key in self.quarters:
            ru, en = self.quarters[key]
            return text, ru, en, "period dictionary"
        if re.fullmatch(r"(?:19|20)\d\d(?:թ[.․]?|г\.?)?", text, re.IGNORECASE):
            year = re.search(r"\d{4}", text).group()
            return text, year, year, "period rule"
        quarter_period = re.fullmatch(r"((?:19|20)\d\d)թ[.․]?\s+([1-4])-(?:ին|րդ)\s+եռամսյակի համար", text, re.IGNORECASE)
        if quarter_period:
            year, quarter = quarter_period.groups()
            return text, f"{quarter}-й квартал {year} г.", f"Q{quarter} {year}", "period rule"
        comparison = re.fullmatch(r"(\d{2,4})թ[.․]?(?:-ը)?\s+(\d{2,4})թ[.․]?(?:-ի)?\s+նկ(?:ատ)?\.\s+%-ով", text, re.IGNORECASE)
        if comparison:
            first, second = (value if len(value) == 4 else "20" + value for value in comparison.groups())
            return text, f"{first} г. в % к {second} г.", f"{first} as % of {second}", "period rule"
        ru_comparison = re.fullmatch(r"((?:19|20)\d\d)г\.\s*В\s*%\s*к\s*((?:19|20)\d\d)г\.", text, re.IGNORECASE)
        if ru_comparison:
            first, second = ru_comparison.groups()
            return f"{first}թ.-ը {second}թ.-ի նկ. %-ով", text, f"{first} as % of {second}", "period rule"
        if re.fullmatch(r"\d{2}[.․]\d{2}[.․]\d{4}\s*-\s*\d{2}[.․]\d{2}[.․]\d{4}թթ[.․]?", text):
            normalized = re.sub(r"թթ[.․]?", "", text.replace("․", "."))
            normalized = re.sub(r"\s*-\s*", "–", normalized)
            return text, normalized, normalized, "period rule"
        for month_key, (month_ru, month_en) in self.months.items():
            if key == f"{month_key} մլն.դրամ":
                return text, f"{month_ru} (млн драмов)", f"{month_en} (million AMD)", "period dictionary"
        composite_suffix = " Արտահանում Ներմուծում Սալդո"
        if source_lang == "hy" and text.endswith(composite_suffix):
            country = text[:-len(composite_suffix)]
            _, country_ru, country_en, _ = self.translate(country, "hy")
            if country_ru and country_en:
                return text, f"{country_ru}: экспорт, импорт, сальдо", f"{country_en}: exports, imports, balance", "curated composite"
        if source_lang == "hy" and text.startswith("Հայտարարատուների կողմից էլեկտրոնային հայտարարագրման համակարգի միջոցով"):
            ru = "Декларанты не заполнили и не направляли таможенным органам анкеты, предусмотренные пунктом 10.1 Порядка электронного таможенного декларирования, утверждённого решением Правительства Республики Армения от 30 марта 2017 г. № 546-Н."
            en = "Declarants did not complete or submit to customs authorities the questionnaires required by point 10.1 of the electronic customs declaration procedure approved by Government of Armenia Decision No. 546-N of 30 March 2017."
            return text, ru, en, "curated"
        if source_lang == "hy":
            title_ru, title_en = translate_title(text)
            if title_ru and title_en:
                return text, title_ru, title_en, "curated title template"
        values = {"hy": text if source_lang == "hy" else None, "ru": text if source_lang == "ru" else None, "en": text if source_lang == "en" else None}
        return values["hy"], values["ru"], values["en"], "untranslated"
