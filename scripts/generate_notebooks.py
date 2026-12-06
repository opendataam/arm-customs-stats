from __future__ import annotations

import json
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]

TEXT = {
    "en": {
        "title": "Armenia customs statistics: DuckDB examples",
        "intro": "This notebook uses `data/arm_customs_stats.duckdb` in **read-only** mode. It demonstrates SQL queries, trilingual contexts, provenance and visualisation. The stored outputs let you read it without running any code. The source description and current row counts are read from the current database snapshot.",
        "workflow": "Run all cells from top to bottom. The setup cell finds the repository root from the current directory, so the notebook works both from JupyterLab and from the automated runner. `make notebooks` executes all three language versions; `make lab` opens JupyterLab.",
        "overview": "## 1. Database overview\n\n`v_observation` is the main trilingual view. `observation` contains normalized numeric cells; `raw_table_cell` preserves source cells; `meta_*` tables describe publications and files; `qc_*` tables expose quality checks. Typed HTML series are available in `v_declaration_method_share` and `v_inspection_stat`.\n\n**Do not sum observations by year across the whole database.** Publications, editions, units, totals and detail rows overlap. Select an `item_id`, inspect its contexts and units, and only then aggregate.",
        "overall_structure": "## 2. Overall commodity structure of exports and imports\n\nThis example uses comparable **2025 first-half** publications: item 974 for exports and item 976 for imports. SQL sums monetary HS4 cells with `column_en = '2025 | Value'`, groups them by two-digit CN FEA chapter and calculates each chapter's share within the corresponding flow. Quantities and EAEU subtotals are excluded. These item IDs are snapshot-specific; use `v_sources` to find equivalent publications after an update.",
        "country_structure": "## 3. Commodity structure by partner country\n\nItems 973 and 975 provide country–commodity statistics for the same period. The examples cover Russia, China, Germany and Iran. The country is the first component of `row_en`; monetary columns are selected by the prefix `2025 | Value`. Values are thousand USD. The summary table shows country totals, while four panels compare the five largest chapters by combined export/import value. Percentages are normalized within each country and flow. Edit the country list in SQL to explore other partners.",
        "declaration": "## 4. Customs declaration methods\n\nThese rows come from the HTML tables of section 10. Each quarter contains self-declaration and customs-broker shares. The query below uses the English method names; the Russian and Armenian notebooks use their corresponding columns. Percentages are stored as values such as `32.95`, not `0.3295`.",
        "inspection": "## 5. Product inspections\n\nSection 11 contains inspection counts and their shares. The source publishes two different rows labelled **2026 Q2**. Both are retained with different `source_row` values; the vertical segment in the chart is intentional and is not treated as an automatic correction.",
        "observations": "## 6. Generic observations and translations\n\nThe next query finds gold (`hs_code = '7108'`) in 2025 export commodity-group publications. `row_*` and `column_*` retain the source header paths in three languages. `measure` and `flow` are heuristic attributes and can be `NULL`; use the full context when necessary.",
        "editions": "The chart isolates columns whose English context is exactly `2025 | Value`, excluding quantities and EAEU subtotals. Each bar is a separate publication edition. **The bars are not additive**: they compare published values rather than components of one total. Values remain in the source unit, thousand USD.",
        "provenance": "## 7. Trace a value to its source\n\nEvery observation has workbook/PDF-page coordinates. The example takes the first gold observation and joins it back to `raw_table_cell`, `meta_sheet` and `meta_file`. Use this path whenever a label or inferred attribute needs verification.",
        "translations": "## 8. Translation provenance and quality\n\n`dim_label.translation_method` distinguishes curated and reference translations from proper names, source descriptions and source errors. A source-form exception is not counted as a translation. `qc_summary` contains the current quality gates: `FAIL` requires correction; `WARN` describes a known source limitation or anomaly.",
        "custom": "## 9. Adapt a query\n\nChoose one `item_id` and inspect all three language versions of its row and column contexts. The example uses a SQL parameter instead of interpolating text. Add filters for year, measure, HS code and units as needed. Use `v_sources` to discover publication identifiers.",
        "finish": "## What to check before analysis\n\n- Select a publication or edition with `item_id`; do not combine editions blindly.\n- Check `unit_hint`, row/column contexts, totals and subtotals.\n- Treat `NULL` inferred attributes as unknown, not zero.\n- Check `qc_summary` and the detailed `qc_*` tables.\n- Use `raw_table_cell` and the original URL for authoritative verification.\n\nThe final cell closes the read-only connection. Restart the kernel after rebuilding the database.",
        "overall_title": "Commodity structure of exports and imports, 2025 H1",
        "country_structure_title": "Commodity structure by partner country, 2025 H1",
        "chapter": "CN FEA chapter",
        "flow_share": "Share of the corresponding export/import total, %",
        "export": "Export",
        "import": "Import",
        "declaration_title": "Customs declaration methods",
        "inspection_title": "Product inspection cases",
        "gold_title": "Gold values by publication edition (not additive)",
        "year": "Year",
        "share": "Share, %",
        "cases": "Inspection cases",
        "item": "Publication item_id",
        "kusd": "Thousand USD",
    },
    "ru": {
        "title": "Таможенная статистика Армении: примеры DuckDB",
        "intro": "Тетрадь использует `data/arm_customs_stats.duckdb` в режиме **только чтение**. В ней показаны SQL-запросы, трёхъязычные контексты, происхождение значений и визуализация. Сохранённые результаты позволяют читать тетрадь без выполнения кода. Снимок, количество документов и текущее число строк определяются по используемой базе данных и её манифесту.",
        "workflow": "Выполняйте ячейки последовательно сверху вниз. Ячейка настройки находит корень репозитория из текущего каталога, поэтому тетрадь работает и в JupyterLab, и в автоматическом запуске. `make notebooks` выполняет все три языковые версии, а `make lab` открывает JupyterLab.",
        "overview": "## 1. Обзор базы данных\n\n`v_observation` — основное трёхъязычное представление. `observation` содержит нормализованные числовые ячейки, `raw_table_cell` — исходные ячейки, `meta_*` — публикации и файлы, `qc_*` — проверки качества. Типизированные HTML-ряды доступны в `v_declaration_method_share` и `v_inspection_stat`.\n\n**Нельзя суммировать наблюдения по году по всей базе.** Публикации, редакции, единицы, итоги и детальные строки перекрываются. Сначала выберите `item_id`, изучите контексты и единицы и только затем агрегируйте.",
        "overall_structure": "## 2. Общая товарная структура экспорта и импорта\n\nИспользуются сопоставимые публикации за **первое полугодие 2025 года**: элемент 974 для экспорта и 976 для импорта. SQL суммирует денежные ячейки HS4 с `column_en = '2025 | Value'`, группирует их по двузначным главам ТН ВЭД и вычисляет долю каждой главы внутри соответствующего потока. Количество и промежуточные итоги ЕАЭС исключены. Эти `item_id` относятся к текущему снимку; после обновления найдите соответствующие публикации через `v_sources`.",
        "country_structure": "## 3. Товарная структура по странам-партнёрам\n\nЭлементы 973 и 975 содержат страна–товарную статистику за тот же период. В примерах использованы Россия, Китай, Германия и Иран. Страна берётся из первой части `row_en`, денежные колонки выбираются по префиксу `2025 | Value`. Значения выражены в тысячах долларов США. Сводная таблица показывает итоги по странам, а четыре панели — пять крупнейших глав по совокупной стоимости экспорта и импорта. Проценты рассчитаны внутри каждой страны и потока. Измените список стран в SQL для анализа других партнёров.",
        "declaration": "## 4. Способы таможенного декларирования\n\nСтроки получены из HTML-таблиц раздела 10. Для каждого квартала указаны доли самостоятельного декларирования и декларирования через таможенного представителя. В русской тетради используются русские названия способов. Проценты хранятся как `32.95`, а не `0.3295`.",
        "inspection": "## 5. Проверки товаров\n\nРаздел 11 содержит количество проверок и их доли. В источнике две разные строки обозначены как **2-й квартал 2026 года**. Обе сохранены с разными `source_row`; вертикальный участок графика показывает эту пару и не выбирает автоматически одну из редакций.",
        "observations": "## 6. Обобщённые наблюдения и переводы\n\nСледующий запрос находит золото (`hs_code = '7108'`) в публикациях экспорта по товарным группам за 2025 год. Поля `row_*` и `column_*` сохраняют пути заголовков на трёх языках. `measure` и `flow` определяются эвристически и могут быть `NULL`; в таких случаях используйте полный контекст.",
        "editions": "На графике выбраны только колонки с английским контекстом `2025 | Value`, без количества и промежуточных итогов ЕАЭС. Каждый столбец — отдельная редакция публикации. **Складывать столбцы нельзя**: они сравнивают опубликованные значения, а не части одного итога. Значения даны в исходной единице — тысячах долларов США.",
        "provenance": "## 7. Переход от значения к источнику\n\nУ каждого наблюдения есть координаты в книге или на странице PDF. В примере первое наблюдение по золоту связывается с `raw_table_cell`, `meta_sheet` и `meta_file`. Используйте этот путь всегда, когда нужно проверить подпись или автоматически определённый признак.",
        "translations": "## 8. Происхождение переводов и качество\n\n`dim_label.translation_method` различает курируемые и справочные переводы, имена собственные, исходные описания и ошибки источника. Повторение исходного имени не считается переводом. `qc_summary` содержит текущие проверки: `FAIL` требует исправления, `WARN` описывает известное ограничение или аномалию источника.",
        "custom": "## 9. Как изменить запрос\n\nВыберите один `item_id` и посмотрите контексты строк и колонок на всех трёх языках. В примере применяется SQL-параметр вместо подстановки текста. Добавьте фильтры по году, показателю, коду ТН ВЭД и единицам. Идентификаторы публикаций можно найти через `v_sources`.",
        "finish": "## Что проверить перед анализом\n\n- Выберите публикацию или редакцию через `item_id`; не объединяйте редакции без проверки.\n- Проверяйте `unit_hint`, контексты, итоги и промежуточные итоги.\n- `NULL` в вычисленных признаках означает неизвестно, а не ноль.\n- Проверяйте `qc_summary` и подробные таблицы `qc_*`.\n- Для авторитетной проверки используйте `raw_table_cell` и исходный URL.\n\nПоследняя ячейка закрывает соединение только для чтения. После пересборки базы перезапустите ядро.",
        "overall_title": "Товарная структура экспорта и импорта, I полугодие 2025",
        "country_structure_title": "Товарная структура по странам-партнёрам, I полугодие 2025",
        "chapter": "Глава ТН ВЭД",
        "flow_share": "Доля в соответствующем итоге экспорта/импорта, %",
        "export": "Экспорт",
        "import": "Импорт",
        "declaration_title": "Способы таможенного декларирования",
        "inspection_title": "Количество проверок товаров",
        "gold_title": "Значения по золоту по редакциям (не суммировать)",
        "year": "Год",
        "share": "Доля, %",
        "cases": "Количество проверок",
        "item": "item_id публикации",
        "kusd": "Тысячи долларов США",
    },
    "hy": {
        "title": "Հայաստանի մաքսային վիճակագրություն. DuckDB օրինակներ",
        "intro": "Նոթատետրն օգտագործում է `data/arm_customs_stats.duckdb`-ը **միայն կարդալու** ռեժիմով։ Այն ցույց է տալիս SQL հարցումներ, եռալեզու համատեքստեր, արժեքների ծագում և գրաֆիկներ։ Պահված արդյունքները թույլ են տալիս կարդալ առանց կոդը գործարկելու։ Պատկերի ամսաթիվը, փաստաթղթերի քանակը և տողերի ընթացիկ թվերը որոշվում են օգտագործվող բազայի և դրա մանիֆեստի միջից։",
        "workflow": "Գործարկեք բջիջները վերևից ներքև։ Կարգավորման բջիջը գտնում է պահոցի արմատը ընթացիկ պանակից, ուստի նոթատետրն աշխատում է և JupyterLab-ում, և ավտոմատ գործարկման դեպքում։ `make notebooks`-ը գործարկում է երեք լեզվական տարբերակները, `make lab`-ը բացում է JupyterLab-ը։",
        "overview": "## 1. Բազայի ակնարկ\n\n`v_observation`-ը հիմնական եռալեզու ներկայացումն է։ `observation`-ը պահում է նորմալացված թվային բջիջները, `raw_table_cell`-ը՝ սկզբնական բջիջները, `meta_*`-ը՝ հրապարակումներն ու ֆայլերը, `qc_*`-ը՝ որակի ստուգումները։ Տիպավորված HTML շարքերը հասանելի են `v_declaration_method_share` և `v_inspection_stat`-ում։\n\n**Մի գումարեք ամբողջ բազայի դիտարկումները ըստ տարվա։** Հրապարակումները, տարբերակները, միավորները, ընդհանուր և մանրամասն տողերը համընկնում են։ Նախ ընտրեք `item_id`, ստուգեք համատեքստերն ու միավորները և միայն հետո միավորեք։",
        "overall_structure": "## 2. Արտահանման և ներմուծման ընդհանուր ապրանքային կառուցվածք\n\nՕրինակն օգտագործում է **2025 թվականի առաջին կիսամյակի** համադրելի հրապարակումները՝ արտահանման համար 974 տարրը և ներմուծման համար 976 տարրը։ SQL-ը գումարում է HS4 դրամական բջիջները, ուր `column_en = '2025 | Value'`, խմբավորում ըստ ԱՏԳ ԱԱ երկնիշ բաժնի և հաշվում յուրաքանչյուր բաժնի կշիռը համապատասխան հոսքի ներսում։ Քանակներն ու ԵԱՏՄ ենթագումարները բացառված են։ Այս ID-ները վերաբերում են ընթացիկ պատկերին․ թարմացումից հետո համապատասխան հրապարակումները գտնեք `v_sources`-ում։",
        "country_structure": "## 3. Ապրանքային կառուցվածքը ըստ գործընկեր երկրի\n\n973 և 975 տարրերը նույն ժամանակաշրջանի երկիր–ապրանք վիճակագրություն են պարունակում։ Օրինակներում են Ռուսաստանը, Չինաստանը, Գերմանիան և Իրանը։ Երկիրը վերցվում է `row_en`-ի առաջին մասից, դրամական սյուները ընտրվում են `2025 | Value` նախածանցով։ Արժեքները հազար ԱՄՆ դոլար են։ Ամփոփ աղյուսակը ցույց է տալիս երկրների գումարները, իսկ չորս վահանակները՝ արտահանման և ներմուծման համախմբված արժեքով հինգ խոշորագույն բաժինները։ Տոկոսները հաշվվում են յուրաքանչյուր երկրի և հոսքի ներսում։ Այլ երկրների համար փոփոխեք SQL-ի երկրների ցանկը։",
        "declaration": "## 4. Մաքսային հայտարարագրման եղանակներ\n\nՏողերը ստացված են 10-րդ բաժնի HTML աղյուսակներից։ Յուրաքանչյուր եռամսյակ ունի ինքնահայտարարագրման և մաքսային միջնորդի տեսակարար կշիռներ։ Այս տարբերակում օգտագործվում են եղանակների հայերեն անվանումները։ Տոկոսները պահվում են որպես `32.95`, ոչ թե `0.3295`։",
        "inspection": "## 5. Ապրանքների զննումներ\n\n11-րդ բաժինը պարունակում է զննումների քանակ և տեսակարար կշիռ։ Աղբյուրում երկու տարբեր տող նշված են որպես **2026 թվականի 2-րդ եռամսյակ**։ Երկուսն էլ պահվում են տարբեր `source_row` արժեքներով․ գրաֆիկի ուղղահայաց հատվածը ցույց է տալիս այս զույգը և չի ընտրում տարբերակներից մեկը։",
        "observations": "## 6. Ընդհանուր դիտարկումներ և թարգմանություններ\n\nՀաջորդ հարցումը գտնում է ոսկին (`hs_code = '7108'`) 2025 թվականի արտահանման ապրանքախմբերի հրապարակումներում։ `row_*` և `column_*` դաշտերը պահում են վերնագրերի ուղիները երեք լեզվով։ `measure` և `flow`-ը որոշվում են ավտոմատ և կարող են լինել `NULL`․ անհրաժեշտության դեպքում օգտագործեք ամբողջ համատեքստը։",
        "editions": "Գրաֆիկում ընտրված են միայն `2025 | Value` անգլերեն համատեքստ ունեցող սյուները՝ բացառելով քանակն ու ԵԱՏՄ ենթագումարները։ Յուրաքանչյուր սյուն առանձին հրապարակման տարբերակ է։ **Սյուները գումարվող չեն**․ դրանք համեմատում են հրապարակված արժեքները, ոչ թե մեկ ընդհանուր գումարի մասեր։ Արժեքները սկզբնական միավորով են՝ հազար ԱՄՆ դոլար։",
        "provenance": "## 7. Արժեքից դեպի աղբյուր\n\nՅուրաքանչյուր դիտարկում ունի գրքի կամ PDF էջի կոորդինատներ։ Օրինակում ոսկու առաջին դիտարկումը կապվում է `raw_table_cell`, `meta_sheet` և `meta_file` աղյուսակներին։ Օգտագործեք այս ուղին, երբ պետք է ստուգել պիտակը կամ ավտոմատ որոշված դաշտը։",
        "translations": "## 8. Թարգմանության ծագում և որակ\n\n`dim_label.translation_method`-ը տարբերակում է խմբագրված և տեղեկատվական թարգմանությունները, հատուկ անվանումները, սկզբնական նկարագրություններն ու աղբյուրի սխալները։ Սկզբնական անվան կրկնությունը թարգմանություն չի համարվում։ `qc_summary`-ն պարունակում է ընթացիկ ստուգումները․ `FAIL`-ը պահանջում է ուղղում, `WARN`-ը նկարագրում է աղբյուրի հայտնի սահմանափակում կամ անոմալիա։",
        "custom": "## 9. Հարցումը հարմարեցնել\n\nԸնտրեք մեկ `item_id` և դիտեք տողերի ու սյուների համատեքստերը երեք լեզվով։ Օրինակում օգտագործվում է SQL պարամետր՝ տեքստի փոխարինման փոխարեն։ Ավելացրեք տարվա, չափի, ԱՏԳ ԱԱ կոդի և միավորների զտիչներ։ Հրապարակումների ID-ները գտնեք `v_sources`-ում։",
        "finish": "## Ինչ ստուգել վերլուծությունից առաջ\n\n- Ընտրեք հրապարակում կամ տարբերակ `item_id`-ով և չխառնեք տարբերակները։\n- Ստուգեք `unit_hint`-ը, համատեքստերը, ընդհանուր և ենթագումարները։\n- Ավտոմատ դաշտերի `NULL`-ը նշանակում է անհայտ, ոչ թե զրո։\n- Ստուգեք `qc_summary`-ն և մանրամասն `qc_*` աղյուսակները։\n- Հեղինակավոր ստուգման համար օգտագործեք `raw_table_cell`-ը և սկզբնական URL-ը։\n\nՎերջին բջիջը փակում է միայն կարդալու կապը։ Բազան վերակառուցելուց հետո վերագործարկեք միջուկը։",
        "overall_title": "Արտահանման և ներմուծման ապրանքային կառուցվածք, 2025 թ. առաջին կիսամյակ",
        "country_structure_title": "Ապրանքային կառուցվածք ըստ գործընկեր երկրի, 2025 թ. առաջին կիսամյակ",
        "chapter": "ԱՏԳ ԱԱ բաժին",
        "flow_share": "Կշիռը համապատասխան արտահանման/ներմուծման գումարում, %",
        "export": "Արտահանում",
        "import": "Ներմուծում",
        "declaration_title": "Մաքսային հայտարարագրման եղանակներ",
        "inspection_title": "Ապրանքների զննումների քանակ",
        "gold_title": "Ոսկու արժեքները ըստ հրապարակման տարբերակի (չգումարել)",
        "year": "Տարի",
        "share": "Տեսակարար կշիռ, %",
        "cases": "Զննումների քանակ",
        "item": "Հրապարակման item_id",
        "kusd": "Հազար ԱՄՆ դոլար",
    },
}


def py(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def md_cell(text: str):
    return nbformat.v4.new_markdown_cell(text)


def code_cell(text: str):
    return nbformat.v4.new_code_cell(text.strip())


def build_notebook(lang: str):
    t = TEXT[lang]
    links = [
        f"[English]({'examples.ipynb' if lang == 'en' else '../en/examples.ipynb'})",
        f"[Հայերեն]({'examples.ipynb' if lang == 'hy' else '../hy/examples.ipynb'})",
        f"[Русский]({'examples.ipynb' if lang == 'ru' else '../ru/examples.ipynb'})",
    ]
    header = f"# {t['title']}\n\n{' | '.join(links)}\n\n{t['intro']}"
    setup = """
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
import pandas as pd
from IPython.display import display

ROOT = Path.cwd()
while not (ROOT / "pyproject.toml").exists() and ROOT != ROOT.parent:
    ROOT = ROOT.parent
DB_PATH = ROOT / "data" / "arm_customs_stats.duckdb"
assert DB_PATH.exists(), f"Database not found: {DB_PATH}"

con = duckdb.connect(str(DB_PATH), read_only=True)
pd.set_option("display.max_columns", 30)
pd.set_option("display.max_colwidth", 80)
plt.rcParams["figure.figsize"] = (10, 5)
plt.rcParams["axes.grid"] = True


def sql(query):
    return con.execute(query).df()

print(f"Database: {DB_PATH.relative_to(ROOT)}")
print("Connection: read-only")
"""
    overview = f"""
overview = sql(\"\"\"
SELECT type_id, type_{lang} AS section,
       count(*) AS observations,
       min(year) AS first_year,
       max(year) AS last_year
FROM v_observation
GROUP BY ALL
ORDER BY type_id
\"\"\")
display(overview)
"""
    overall_query = f"""
overall_structure = sql(\"\"\"
WITH chapter_values AS (
    SELECT CASE item_id WHEN 974 THEN 'export' ELSE 'import' END AS flow,
           left(hs_code, 2) AS hs2,
           sum(value_number) AS value_kusd
    FROM v_observation
    WHERE item_id IN (974, 976) AND year = 2025
      AND length(hs_code) = 4 AND column_en = '2025 | Value'
    GROUP BY ALL
), flow_totals AS (
    SELECT flow, sum(value_kusd) AS flow_total
    FROM chapter_values
    GROUP BY ALL
)
SELECT v.flow, v.hs2,
       coalesce(h.name_{lang}, v.hs2) AS chapter,
       v.value_kusd,
       round(100 * v.value_kusd / t.flow_total, 3) AS share_pct
FROM chapter_values v
JOIN flow_totals t USING (flow)
LEFT JOIN dim_hs h ON h.hs_code = v.hs2 AND h.level = 2
ORDER BY v.flow, v.value_kusd DESC
\"\"\")
assert set(overall_structure["flow"]) == {{"export", "import"}}
display(overall_structure.head(12))
"""
    overall_plot = f"""
chapter_totals = overall_structure.groupby(["hs2", "chapter"], as_index=False)["value_kusd"].sum()
top_chapters = chapter_totals.nlargest(10, "value_kusd").sort_values("value_kusd")
selected = overall_structure.merge(top_chapters[["hs2"]], on="hs2")
selected["label"] = selected["hs2"] + " — " + selected["chapter"].str.slice(0, 55)
label_order = (top_chapters["hs2"] + " — " + top_chapters["chapter"].str.slice(0, 55)).tolist()
pivot = selected.pivot(index="label", columns="flow", values="share_pct").fillna(0).reindex(label_order)

fig, ax = plt.subplots(figsize=(11, 7))
positions = list(range(len(pivot)))
ax.barh([p - 0.2 for p in positions], pivot["export"], height=0.4, label={py(t['export'])})
ax.barh([p + 0.2 for p in positions], pivot["import"], height=0.4, label={py(t['import'])})
ax.set_yticks(positions, pivot.index)
ax.set_title({py(t['overall_title'])})
ax.set_xlabel({py(t['flow_share'])})
ax.set_ylabel({py(t['chapter'])})
ax.legend()
fig.tight_layout()
plt.show()
"""
    country_query = f"""
country_structure = sql(\"\"\"
WITH selected_countries AS (
    SELECT * FROM (VALUES
        ('Russian Federation', 643), ('China', 156),
        ('Germany', 276), ('Iran', 364)
    ) AS x(country, country_code)
), country_values AS (
    SELECT split_part(row_en, ' | ', 1) AS country,
           CASE item_id WHEN 973 THEN 'export' ELSE 'import' END AS flow,
           left(hs_code, 2) AS hs2,
           sum(value_number) AS value_kusd
    FROM v_observation
    JOIN selected_countries sc ON sc.country = split_part(row_en, ' | ', 1)
    WHERE item_id IN (973, 975) AND year = 2025 AND length(hs_code) = 4
      AND column_en LIKE '2025 | Value%'
    GROUP BY ALL
), country_totals AS (
    SELECT country, flow, sum(value_kusd) AS country_total
    FROM country_values
    GROUP BY ALL
)
SELECT v.country, coalesce(c.name_{lang}, v.country) AS country_label,
       v.flow, v.hs2, coalesce(h.name_{lang}, v.hs2) AS chapter,
       v.value_kusd,
       round(100 * v.value_kusd / t.country_total, 3) AS share_pct
FROM country_values v
JOIN country_totals t USING (country, flow)
JOIN selected_countries sc ON sc.country = v.country
JOIN dim_country c ON c.country_code = sc.country_code
LEFT JOIN dim_hs h ON h.hs_code = v.hs2 AND h.level = 2
ORDER BY v.country, v.flow, v.value_kusd DESC
\"\"\")
assert country_structure["country"].nunique() == 4
country_summary = country_structure.groupby(["country_label", "flow"], as_index=False)["value_kusd"].sum()
country_summary["flow"] = country_summary["flow"].map({{"export": {py(t['export'])}, "import": {py(t['import'])}}})
display(country_summary.pivot(index="country_label", columns="flow", values="value_kusd").round(1))
"""
    country_plot = f"""
selected_countries = ["Russian Federation", "China", "Germany", "Iran"]
fig, axes = plt.subplots(2, 2, figsize=(16, 12))
for ax, country in zip(axes.flat, selected_countries):
    subset = country_structure[country_structure["country"] == country]
    totals = subset.groupby(["hs2", "chapter"], as_index=False)["value_kusd"].sum()
    top = totals.nlargest(5, "value_kusd").sort_values("value_kusd")
    selected = subset.merge(top[["hs2"]], on="hs2")
    selected["label"] = selected["hs2"] + " — " + selected["chapter"].str.slice(0, 45)
    label_order = (top["hs2"] + " — " + top["chapter"].str.slice(0, 45)).tolist()
    pivot = selected.pivot(index="label", columns="flow", values="share_pct").fillna(0)
    pivot = pivot.reindex(label_order).reindex(columns=["export", "import"], fill_value=0)
    positions = list(range(len(pivot)))
    ax.barh([p - 0.2 for p in positions], pivot["export"], height=0.4, label={py(t['export'])})
    ax.barh([p + 0.2 for p in positions], pivot["import"], height=0.4, label={py(t['import'])})
    ax.set_yticks(positions, pivot.index)
    ax.set_title(subset["country_label"].iloc[0])
    ax.set_xlabel({py(t['flow_share'])})
    ax.set_ylabel({py(t['chapter'])})
    ax.tick_params(axis="y", labelsize=9)
axes.flat[0].legend()
fig.suptitle({py(t['country_structure_title'])}, fontsize=16)
fig.tight_layout(rect=(0, 0, 1, 0.97))
plt.show()
"""
    declarations = f"""
declarations = sql(\"\"\"
SELECT year, quarter, method_{lang} AS method, share_pct
FROM v_declaration_method_share
ORDER BY year, quarter, method
\"\"\")
declarations["period"] = declarations["year"] + (declarations["quarter"] - 1) / 4
display(declarations.head(8))
"""
    declaration_plot = f"""
fig, ax = plt.subplots()
for method, group in declarations.groupby("method"):
    ax.plot(group["period"], group["share_pct"], marker="o", label=method)
ax.set_title({py(t['declaration_title'])})
ax.set_xlabel({py(t['year'])})
ax.set_ylabel({py(t['share'])})
ax.set_xticks(sorted(declarations["year"].unique()))
ax.legend()
fig.tight_layout()
plt.show()
"""
    inspections = '''
inspections = sql("""
SELECT item_id, source_row, year, quarter, inspection_cases, share_pct
FROM v_inspection_stat
ORDER BY year, quarter, source_row
""")
inspections["period"] = inspections["year"] + (inspections["quarter"] - 1) / 4
display(inspections.tail(10))

duplicates = sql("SELECT * FROM qc_duplicate_inspection_period")
display(duplicates)
'''
    inspection_plot = f"""
fig, ax = plt.subplots()
ax.plot(inspections["period"], inspections["inspection_cases"], marker="o")
ax.set_title({py(t['inspection_title'])})
ax.set_xlabel({py(t['year'])})
ax.set_ylabel({py(t['cases'])})
ax.set_xticks(sorted(inspections["year"].unique()))
fig.tight_layout()
plt.show()
"""
    gold = f"""
gold = sql(\"\"\"
SELECT observation_id, item_id, item_{lang} AS publication,
       year, row_{lang} AS row_context, column_{lang} AS column_context,
       value_number, unit_hint, source_url
FROM v_observation
WHERE hs_code = '7108' AND year = 2025 AND type_id = 4
  AND measure = 'value' AND item_en ILIKE '%commodity group%'
ORDER BY item_id, row_num, col_num
\"\"\")
display(gold)
"""
    gold_values = f"""
gold_values = sql(\"\"\"
SELECT item_id, item_{lang} AS publication, value_number
FROM v_observation
WHERE hs_code = '7108' AND year = 2025 AND type_id = 4
  AND measure = 'value' AND item_en ILIKE '%commodity group%'
  AND column_en = '2025 | Value'
ORDER BY item_id
\"\"\")
display(gold_values)
"""
    gold_plot = f"""
fig, ax = plt.subplots()
ax.bar(gold_values["item_id"].astype(str), gold_values["value_number"])
ax.set_title({py(t['gold_title'])})
ax.set_xlabel({py(t['item'])})
ax.set_ylabel({py(t['kusd'])})
fig.tight_layout()
plt.show()
"""
    provenance = '''
selected_id = int(gold.iloc[0]["observation_id"])
provenance = sql(f"""
SELECT o.observation_id, f.file_id, s.sheet_name,
       o.row_num, o.col_num, c.text_raw, c.text_clean,
       c.value_number, c.formula, f.url
FROM observation o
JOIN raw_table_cell c USING (file_id, sheet_index, row_num, col_num)
JOIN meta_sheet s USING (file_id, sheet_index)
JOIN meta_file f USING (file_id)
WHERE o.observation_id = {selected_id}
""")
display(provenance)
'''
    translations = '''
translation_methods = sql("""
SELECT translation_method, count(*) AS labels
FROM dim_label
GROUP BY ALL
ORDER BY labels DESC
""")
display(translation_methods)

quality = sql("SELECT * FROM qc_summary ORDER BY check_name")
display(quality)
'''
    custom = '''
my_item_id = 940
custom = con.execute("""
SELECT item_id, year,
       row_hy, row_ru, row_en,
       column_hy, column_ru, column_en,
       value_number, unit_hint, source_url
FROM v_observation
WHERE item_id = ?
LIMIT 20
""", [my_item_id]).df()
display(custom)
'''
    cells = [
        md_cell(header),
        md_cell(t["workflow"]),
        code_cell(setup),
        md_cell(t["overview"]),
        code_cell(overview),
        md_cell(t["overall_structure"]),
        code_cell(overall_query),
        code_cell(overall_plot),
        md_cell(t["country_structure"]),
        code_cell(country_query),
        code_cell(country_plot),
        md_cell(t["declaration"]),
        code_cell(declarations),
        code_cell(declaration_plot),
        md_cell(t["inspection"]),
        code_cell(inspections),
        code_cell(inspection_plot),
        md_cell(t["observations"]),
        code_cell(gold),
        md_cell(t["editions"]),
        code_cell(gold_values),
        code_cell(gold_plot),
        md_cell(t["provenance"]),
        code_cell(provenance),
        md_cell(t["translations"]),
        code_cell(translations),
        md_cell(t["custom"]),
        code_cell(custom),
        md_cell(t["finish"]),
        code_cell("con.close()"),
    ]
    notebook = nbformat.v4.new_notebook(cells=cells)
    notebook.metadata.update({
        "kernelspec": {"display_name": "Python 3 (ipykernel)", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
    })
    return notebook


def main() -> None:
    for lang in ("en", "hy", "ru"):
        path = ROOT / "docs" / lang / "examples.ipynb"
        nbformat.write(build_notebook(lang), path)
        print(path)


if __name__ == "__main__":
    main()
