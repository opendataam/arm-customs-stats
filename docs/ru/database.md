# База DuckDB

[English](../en/database.md) | [Հայերեն](../hy/database.md) | **Русский**

Результат — `data/arm_customs_stats.duckdb`. `make build` создаёт временную базу и атомарно заменяет готовый файл,
а не добавляет повторно обновлённые источники. Сборка использует только `data/catalog/`, `data/reference/` и локальные
файлы `data/raw/`.

Полный список колонок и число строк — в [словаре данных](../data_dictionary.md), созданном из каталога DuckDB.
Описания также хранятся в `COMMENT ON TABLE`, `COMMENT ON COLUMN` и `COMMENT ON VIEW`.

## Принципы

1. **Происхождение прежде всего.** От наблюдения можно перейти к публикации, документу, листу или странице PDF,
   ячейке и исходному URL.
2. **Исходный слой без потерь.** Сохраняются все непустые ячейки таблиц Excel и PDF, включая старый текст, формулы и
   логические значения. Скачанные оригиналы хранятся отдельно.
3. **Единая обобщённая модель.** Макеты слишком различаются для одной широкой таблицы торговли. `observation` хранит
   одну числовую ячейку показателя, а упорядоченные контексты строки и колонки — смысл многострочных и объединённых
   заголовков.
4. **Полезные типизированные признаки.** `year`, `flow`, `measure` и `hs_code` заполняются при надёжном определении;
   в неоднозначных случаях остаётся `NULL`, а не предположение.
5. **Языки вне фактов.** Отдельные подписи и составные контексты имеют поля `hy`, `ru`, `en`. Числовые факты не зависят
   от языка отчёта.
6. **Без пересчёта единиц.** Значения остаются в единицах источника. В `unit_hint` и заголовках указаны тысячи/миллионы,
   драмы/доллары, тонны, штуки и проценты; проверяйте их до агрегации.
7. **Особенности источника сохраняются.** Итоги и детальные строки, повторные кварталы, редакции и вероятные ошибки не
   удаляются молча.

## Схема

```mermaid
erDiagram
    meta_language ||--o{ meta_page : lang
    meta_type ||--o{ meta_publication : type_id
    meta_publication ||--o{ meta_item : publication_id
    meta_item ||--o{ meta_item_file : item_id
    meta_file ||--o{ meta_item_file : file_id
    meta_file ||--o{ meta_sheet : file_id
    meta_file ||--o{ meta_document_text : file_id
    meta_item ||--o{ observation : item_id
    meta_file ||--o{ raw_table_cell : file_id
    meta_sheet ||--o{ observation : file_and_sheet
    dim_context ||--o{ dim_context_label : context_id
    dim_label ||--o{ dim_context_label : label_id
    dim_context ||--o{ observation : row_or_column_context
    dim_hs ||--o{ observation : hs_code
    meta_item ||--o{ raw_html_cell : item_id
    meta_item ||--o{ declaration_method_share : item_id
    meta_item ||--o{ inspection_stat : item_id
    meta_item ||--o{ trade_facilitation_note : item_id
```

### Метаданные

| Таблица | Одна строка |
|---|---|
| `meta_language` | армянский, русский или английский и префикс сайта |
| `meta_page` | скачанная языковая версия страницы раздела |
| `meta_type` | один из 15 тематических типов с официальными названиями |
| `meta_publication` | текущая или архивная группа публикации и её дата |
| `meta_item` | документ или HTML-элемент и трёхъязычное название |
| `meta_file` | уникальный документ, контрольная сумма и статус разбора |
| `meta_item_file` | принадлежность файла публикации и языку |
| `meta_sheet` | лист Excel или страница PDF с извлечёнными таблицами |
| `meta_document_text` | извлечённый текст страницы PDF или документа DOCX |

### Исходные и нормализованные данные

| Таблица | Содержимое |
|---|---|
| `raw_table_cell` | все непустые ячейки Excel/PDF: исходный и Unicode-текст, число, логическое значение, формула, подпись |
| `observation` | числовая ячейка показателя с координатами, годом/потоком/мерой/кодом ТН ВЭД, значением и единицей |
| `dim_label` | атомарная подпись, переводы и `translation_method` |
| `dim_context` | упорядоченный путь заголовков строки или колонки на трёх языках |
| `dim_context_label` | подписи, составляющие контекст, в исходном порядке |
| `raw_html_cell` | ячейки HTML-таблиц, включая `rowspan` и `colspan` |
| `declaration_method_share` | доли самостоятельного декларирования и таможенного представителя по кварталам |
| `inspection_stat` | количество проверок и доли по кварталам |
| `trade_facilitation_note` | ежемесячные примечания на трёх языках |

`observation.observation_id` стабилен для неизменного упорядоченного снимка. Альтернативный естественный ключ —
`(file_id, sheet_index, row_num, col_num)`; он напрямую связывает наблюдение с `raw_table_cell`.

### Справочники

- `dim_country` — коды стран Armstat и названия на армянском, русском и английском;
- `dim_country_alias` — альтернативные написания стран, связанные с кодами;
- `dim_hs` — 2-, 4- и 10-значные коды ТН ВЭД, иерархия и названия;
- `dim_hs_section` — разделы I–XXI ТН ВЭД.

Это средства поиска и перевода. Исходная подпись сохраняется, даже если отличается от справочного написания.

### Представления

| Представление | Назначение |
|---|---|
| `v_observation` | основной трёхъязычный факт с метаданными, названиями потоков и товаров, контекстами и URL |
| `v_declaration_method_share` | доли деклараций с названиями способов на трёх языках |
| `v_inspection_stat` | данные проверок с годом публикации |
| `v_sources` | все документы и HTML-элементы, метаданные и URL |
| `v_label_translation_coverage` | количество подписей и языковой охват |

`v_observation` содержит `file_lang` для различения параллельных ARM/RU-редакций. Название ТН ВЭД берётся из точного
кода, если доступно, иначе из родительской HS4-позиции; уровень названия указан в `hs_name_hy_level`, `hs_name_ru_level`
и `hs_name_en_level`, поэтому унаследованное имя не следует считать точным переводом HS10. Типизированные HTML-
представления и `v_sources` содержат `source_url` как для файлов, так и для HTML-элементов.

## Правила агрегации

**Нельзя суммировать все строки по году.** Один период может присутствовать в нескольких редакциях, на разных листах и
в итоговых и детальных строках. Сначала выберите `item_id` или публикацию, изучите `row_en`, `column_en` и единицу.
Обобщённый слой специально не объявляет все числа аддитивными.

- `year` — год данных из заголовка, не обязательно год публикации.
- `publication_year` — год редакции на сайте.
- `flow`: `export`, `import`, `mutual`, `total`; при сомнении — `NULL`.
- `measure`: `quantity`, `value`, `weight`, `share`, `importer_count`.
- `hs_code` — строка, связанная с `dim_hs.hs_code`; его наличие не означает, что весь контекст строки является полным
  описанием товара.

## Примеры запросов

Откройте базу через `duckdb data/arm_customs_stats.duckdb -readonly` или Python:

```python
import duckdb
con = duckdb.connect("data/arm_customs_stats.duckdb", read_only=True)
```

Найдите значения по золоту (позиция 7108) в публикациях экспорта по товарным группам (будут показаны разные редакции):

```sql
SELECT item_id, item_en, year, row_en, column_en,
       value_number, unit_hint, source_url
FROM v_observation
WHERE hs_code = '7108' AND year = 2025 AND type_id = 4
  AND measure = 'value' AND item_en ILIKE '%commodity group%'
ORDER BY item_id, row_num, col_num;
```

Ряд долей по способам декларирования:

```sql
SELECT year, quarter, method_en, method_ru, method_hy, share_pct
FROM v_declaration_method_share
ORDER BY year, quarter, method_en;
```

Проверьте повторные кварталы до анализа:

```sql
SELECT * FROM qc_duplicate_inspection_period;

SELECT *
FROM v_inspection_stat
WHERE (year, quarter) IN (
    SELECT year, quarter FROM qc_duplicate_inspection_period
)
ORDER BY year, quarter, source_row;
```

Проследите число до исходной ячейки:

```sql
SELECT c.text_raw, c.text_clean, c.value_number, c.formula,
       s.sheet_name, f.url
FROM observation o
JOIN raw_table_cell c USING (file_id, sheet_index, row_num, col_num)
JOIN meta_sheet s USING (file_id, sheet_index)
JOIN meta_file f USING (file_id)
WHERE o.observation_id = 1;
```

Аудит переводов:

```sql
SELECT * FROM v_label_translation_coverage;
SELECT * FROM qc_untranslated_label ORDER BY context_count DESC;
```

См. [качество данных](data_quality.md) и [сопровождение](maintenance.md).
