from __future__ import annotations

import re

PHRASES = [
    ("ՀՀ արտաքին և փոխադարձ առևտրի ընդհանուր ապրանքաշրջանառությունը", "Общий товарооборот внешней и взаимной торговли Республики Армения", "Total turnover of Armenia's foreign and mutual trade"),
    ("ՀՀ արտաքին և փոխադարձ առևտրի ապրանքային կառուցվածքը", "Товарная структура внешней и взаимной торговли Республики Армения", "Commodity structure of Armenia's foreign and mutual trade"),
    ("ՀՀ արտաքին և փոխադարձ առևտրի առևտրի ապրանքային կառուցվածքը", "Товарная структура внешней и взаимной торговли Республики Армения", "Commodity structure of Armenia's foreign and mutual trade"),
    ("ՀՀ արտահանման և ներմուծման կառուցվածքը արտաքին և փոխադարձ առևտրում", "Структура экспорта и импорта Армении во внешней и взаимной торговле", "Structure of Armenia's exports and imports in foreign and mutual trade"),
    ("ՀՀ արտահանման և ներմուծման կառուցվածքը արտաքին առևտրում", "Структура экспорта и импорта Армении во внешней торговле", "Structure of Armenia's exports and imports in foreign trade"),
    ("ՀՀ արտաքին և փոխադարձ առևտուրն ըստ երկրների խմբերի", "Внешняя и взаимная торговля Республики Армения по группам стран", "Armenia's foreign and mutual trade by country group"),
    ("ՀՀ արտաքին և փոխադարձ առևտրի գործընկերներն առավել բարձր ցուցանիշերով", "Крупнейшие партнёры внешней и взаимной торговли Республики Армения", "Largest partners in Armenia's foreign and mutual trade"),
    ("ՀՀ արտաքին առևտրի գործընկերներն առավել բարձր ցուցանիշերով", "Крупнейшие партнёры внешней торговли Республики Армения", "Largest partners in Armenia's foreign trade"),
    ("ՀՀ արտաքին առևտրի ընդհանուր ապրանքաշրջանառությունը", "Общий товарооборот внешней торговли Республики Армения", "Total turnover of Armenia's foreign trade"),
    ("ՀՀ արտաքին և փոխադարձ առևտուրն ըստ տրանսպորտի տեսակների", "Внешняя и взаимная торговля Республики Армения по видам транспорта", "Armenia's foreign and mutual trade by mode of transport"),
    ("ՀՀ արտաքին առևտուրն ըստ տրանսպորտի տեսակների", "Внешняя торговля Республики Армения по видам транспорта", "Armenia's foreign trade by mode of transport"),
    ("Արտաքին առևտրով ՀՀ-ից արտահանված առավել բարձր մաքսային արժեք ունեցող ապրանքներ", "Товары с наибольшей таможенной стоимостью, экспортированные из Армении во внешней торговле", "Goods with the highest customs value exported from Armenia in foreign trade"),
    ("Արտաքին առևտրով ՀՀ ներմուծված առավել բարձր մաքսային արժեք ունեցող ապրանքներ", "Товары с наибольшей таможенной стоимостью, ввезённые в Армению во внешней торговле", "Goods with the highest customs value imported into Armenia in foreign trade"),
    ("ՀՀ արտաքին առևտուրն ԱՏԳ ԱԱ-ի ապրանքախմբերով", "Внешняя торговля Республики Армения по товарным группам ТН ВЭД ЕАЭС", "Armenia's foreign trade by EAEU CN FEA commodity group"),
    ("ՀՀ արտաքին առևտուրն երկիր-ապրանք կտրվածքով", "Внешняя торговля Республики Армения по странам и товарам", "Armenia's foreign trade by country and commodity"),
    ("ՀՀ արտաքին առևտուրն առանձին երկրների կտրվածքով", "Внешняя торговля Республики Армения по отдельным странам", "Armenia's foreign trade by individual country"),
    ("ՀՀ արտաքին առևտրի ընդհանուր արդյունքները", "Общие итоги внешней торговли Республики Армения", "Overall results of Armenia's foreign trade"),
    ("ՀՀ արտաքին առևտուրն ըստ երկրների խմբերի", "Внешняя торговля Республики Армения по группам стран", "Armenia's foreign trade by country group"),
    ("ՀՀ արտաքին առևտրի ապրանքային կառուցվածքը", "Товарная структура внешней торговли Республики Армения", "Commodity structure of Armenia's foreign trade"),
    ("Ավտոտրանսպորտային միջոցների ներմուծման վիճակագրություն", "Статистика ввоза автотранспортных средств", "Motor vehicle import statistics"),
    ("Ընդհանուր ցուցանիշեր", "Общие показатели", "General indicators"),
    ("Ռազմավարական նշանակություն ունեցող կամ զգայուն ապրանքների արտահանման վիճակագրություն", "Статистика экспорта стратегически важных или чувствительных товаров", "Export statistics for strategically important or sensitive goods"),
    ("Ռազմավարական նշանակություն ունեցող կամ զգայուն ապրանքների ներմուծման վիճակագրություն", "Статистика импорта стратегически важных или чувствительных товаров", "Import statistics for strategically important or sensitive goods"),
    ("Մաքսային արժեքի որոշման մեթոդների վիճակագրական տվյալներ", "Статистические данные методов определения таможенной стоимости", "Statistics on methods of determining customs value"),
]

MONTHS = {
    "հունվար": ("январь", "January"), "փետրվար": ("февраль", "February"), "մարտ": ("март", "March"),
    "ապրիլ": ("апрель", "April"), "մայիս": ("май", "May"), "հունիս": ("июнь", "June"),
    "հուլիս": ("июль", "July"), "օգոստոս": ("август", "August"), "սեպտեմբեր": ("сентябрь", "September"),
    "հոկտեմբեր": ("октябрь", "October"), "նոյեմբեր": ("ноябрь", "November"), "դեկտեմբեր": ("декабрь", "December"),
    "նորեմբեր": ("ноябрь", "November"), "սեպտեմեր": ("сентябрь", "September"), "դեկտեմեր": ("декабрь", "December"),
}
MONTH_RU_PREP = {"январь": "январе", "февраль": "феврале", "март": "марте", "апрель": "апреле", "май": "мае", "июнь": "июне", "июль": "июле", "август": "августе", "сентябрь": "сентябре", "октябрь": "октябре", "ноябрь": "ноябре", "декабрь": "декабре"}


def _year_month(text: str):
    year = re.search(r"(?:19|20)\d\d", text)
    month = next((value for key, value in MONTHS.items() if key in text.casefold()), None)
    return (int(year.group()) if year else None), month


def _suffix(text: str, lang: str) -> str:
    result = re.sub(r"\s+", " ", " " + text.strip()) if text else ""
    replacements = [
        ("` ըստ երկրների խմբերի", " по группам стран" if lang == "ru" else " by country group"),
        ("` երկրների խմբերով", " по группам стран" if lang == "ru" else " by country group"),
        ("` ըստ երկրների", " по странам" if lang == "ru" else " by country"),
        ("հազ. տոննա", "тыс. тонн" if lang == "ru" else "thousand tonnes"),
        ("մլն. ԱՄՆ դոլար", "млн долларов США" if lang == "ru" else "million US dollars"),
        ("1-ին կիսամյակ", "I полугодие" if lang == "ru" else "first half-year"),
        ("1-ին կիս․", "I полугодие" if lang == "ru" else "first half-year"),
        ("I կիսամյակ", "I полугодие" if lang == "ru" else "first half-year"),
        ("1-ին եռամսյակ", "I квартал" if lang == "ru" else "Q1"),
        ("I-III եռամսյակներ", "I–III кварталы" if lang == "ru" else "Q1–Q3"),
        ("I-IX ամիսներ", "январь–сентябрь" if lang == "ru" else "January–September"),
        ("I եռամսյակ", "I квартал" if lang == "ru" else "Q1"),
        ("վիճակագրություն ըստ արժեքի", "статистика по стоимости" if lang == "ru" else "statistics by value"),
        ("վիճակագրություն ըստ քաշի", "статистика по весу" if lang == "ru" else "statistics by weight"),
    ]
    for source, target in replacements:
        result = re.sub(re.escape(source), target, result, flags=re.IGNORECASE)
    for source, (ru, en) in MONTHS.items():
        result = re.sub(re.escape(source), ru if lang == "ru" else en, result, flags=re.IGNORECASE)
    result = re.sub(r"թթ[.․]?", " гг." if lang == "ru" else "", result)
    result = re.sub(r"թ[.․]?", " г." if lang == "ru" else "", result)
    result = re.sub(r"\s+(?:ax6|g[3-7])\b", "", result, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", result).strip()


def translate_title(text: str) -> tuple[str | None, str | None]:
    text = re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()
    year, month = _year_month(text)
    if "սոցիալական նշանակություն ունեցող որոշ ապրանքների" in text and year and month:
        ru = f"Информация об отдельных социально значимых товарах, ввезённых в Армению в {MONTH_RU_PREP[month[0]]} {year} г."
        en = f"Information on selected goods of social importance imported into Armenia in {month[1]} {year}"
        return ru, en
    if "որոշ ապրանքների վերաբերյալ" in text and year and month:
        ru = f"Отчёт об отдельных товарах, ввезённых в Армению в {MONTH_RU_PREP[month[0]]} {year} г."
        en = f"Report on selected goods imported into Armenia in {month[1]} {year}"
        return ru, en
    if "էլեկտրական շարժիչով տրանսպորտային միջոցների քանակի" in text:
        if year and month:
            return (f"Информация о количестве транспортных средств с электродвигателем, ввезённых (задекларированных) в Армению в {MONTH_RU_PREP[month[0]]} {year} г.", f"Number of electric-motor vehicles imported into and declared in Armenia in {month[1]} {year}")
        dates = re.findall(r"\d{2}[.․]\d{2}[.․](?:19|20)\d\d", text)
        if dates:
            period = "–".join(date.replace("․", ".") for date in dates)
            return (f"Информация о количестве транспортных средств с электродвигателем, ввезённых (задекларированных) в Армению за {period}", f"Number of electric-motor vehicles imported into and declared in Armenia during {period}")
    if "կենդանի խոզերի քանակի" in text and year and month:
        return (f"Количество домашних живых свиней кода ТН ВЭД ЕАЭС 0103 92 (кроме 0103 92 110 0), ввезённых в Армению в {MONTH_RU_PREP[month[0]]} {year} г.", f"Domestic live pigs under EAEU CN FEA code 0103 92 (excluding 0103 92 110 0) imported into Armenia in {month[1]} {year}")
    if text.startswith("Կարճ մեթոդաբանական պարզաբանումներ"):
        return "Краткие методологические пояснения", "Brief methodological notes"
    if "N 737-ն որոշում" in text:
        return "Решение Правительства Республики Армения от 28.06.2018 № 737-Н", "Government of Armenia Decision No. 737-N of 28 June 2018"
    if "թիվ 210 որոշում" in text:
        return "Решение Коллегии ЕЭК от 25 декабря 2018 г. № 210 «Об утверждении Методологии статистики внешней и взаимной торговли товарами государств-членов ЕАЭС»", "EEC Collegium Decision No. 210 of 25 December 2018 on the Methodology for Foreign and Mutual Trade Statistics of EAEU Member States"
    if "1926-Ն որոշում" in text:
        return "Решение Правительства Республики Армения от 9 ноября 2023 г. № 1926-Н о порядке ведения статистики внешней и взаимной торговли товарами и специальном порядке ведения таможенной статистики", "Government of Armenia Decision No. 1926-N of 9 November 2023 on foreign and mutual merchandise trade statistics and the special customs statistics procedure"
    if "երրորդ երկրներից (ոչ ԵԱՏՄ)" in text and year:
        return (f"Информация о количестве и таможенной стоимости отдельных товаров, ввезённых в Армению из третьих стран (не ЕАЭС) в {year} г.", f"Quantity and customs value of selected goods imported into Armenia from third countries (non-EAEU) in {year}")
    if text.startswith("Մաքսային արժեքի որոշման մեթոդների վիճակագրական տվյալներ") and year:
        quarter = re.search(r"([1-4])-(?:ին|րդ)\s+եռամսյակի համար", text)
        if quarter:
            q = int(quarter.group(1))
            return (f"Статистические данные методов определения таможенной стоимости за {q}-й квартал {year} г.", f"Statistics on methods of determining customs value for Q{q} {year}")
        return (f"Статистические данные методов определения таможенной стоимости за {year} г.", f"Statistics on methods of determining customs value for {year}")
    for source, ru, en in PHRASES:
        if source in text:
            suffix_ru = _suffix(text.replace(source, ""), "ru")
            suffix_en = _suffix(text.replace(source, ""), "en")
            return (ru + (" " + suffix_ru if suffix_ru else ""), en + (" " + suffix_en if suffix_en else ""))
    return None, None
