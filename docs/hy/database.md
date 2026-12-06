# DuckDB տվյալների բազա

[English](../en/database.md) | **Հայերեն** | [Русский](../ru/database.md)

Արդյունքը `data/arm_customs_stats.duckdb` ֆայլն է։ `make build`-ը ստեղծում է ժամանակավոր բազա և ատոմար փոխարինում
պատրաստի ֆայլը՝ թարմացված աղբյուրը կրկին չկցելու փոխարեն։ Կառուցումն օգտագործում է միայն `data/catalog/`,
`data/reference/` և `data/raw/`-ի լոկալ ֆայլերը։

Սյուների ամբողջական ցանկն ու տողերի թվերը գտնվում են DuckDB կատալոգից ստեղծված
[տվյալների բառարանում](../data_dictionary.md)։ Նկարագրությունները պահվում են նաև `COMMENT ON TABLE`,
`COMMENT ON COLUMN` և `COMMENT ON VIEW` միջոցով։

## Սկզբունքները

1. **Առաջինը ծագումն է։** Յուրաքանչյուր դիտարկումից կարելի է անցնել հրապարակմանը, փաստաթղթին, թերթին կամ PDF էջին,
   բջիջին և սկզբնական URL-ին։
2. **Անկորուստ սկզբնական շերտ։** Պահվում են Excel և PDF աղյուսակների բոլոր ոչ դատարկ բջիջները՝ հին տեքստ, բանաձևեր
   և տրամաբանական արժեքներ։ Ներբեռնված բնօրինակները պահվում են առանձին։
3. **Միասնական ընդհանուր մոդել։** Մակետները չափազանց տարբեր են մեկ լայն առևտրային աղյուսակի համար։ `observation`-ը
   պահում է թվային ցուցանիշի մեկ բջիջ, իսկ տողի և սյունի կարգավորված համատեքստերը՝ բազմաշարք և միացված վերնագրերի
   իմաստը։
4. **Օգտակար տիպավորված դաշտեր։** `year`, `flow`, `measure` և `hs_code`-ը լրացվում են հուսալի որոշման դեպքում,
   անորոշ դեպքում մնում է `NULL`, ոչ թե ենթադրություն։
5. **Լեզուները փաստերից դուրս։** Ատոմար պիտակներն ու կազմված համատեքստերն ունեն `hy`, `ru`, `en` դաշտեր։ Թվային
   փաստերը կախված չեն հաշվետվության լեզվից։
6. **Չկա միավորների փոխակերպում։** Արժեքները մնում են աղբյուրի միավորներով։ `unit_hint`-ում և վերնագրերում կան
   հազար/միլիոն, դրամ/դոլար, տոննա, հատ և տոկոս․ ստուգեք դրանք միավորումից առաջ։
7. **Աղբյուրի առանձնահատկությունները պահվում են։** Ընդհանուր և մանրամասն տողեր, կրկնվող եռամսյակներ, տարբերակներ
   և հնարավոր սխալներ չեն ջնջվում լուռ։

## Կառուցվածքը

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

### Մետատվյալներ

| Աղյուսակ | Մեկ տող |
|---|---|
| `meta_language` | հայերեն, ռուսերեն կամ անգլերեն և կայքի նախածանց |
| `meta_page` | բաժնի էջի ներբեռնված լեզվական տարբերակ |
| `meta_type` | 15 թեմատիկ տեսակներից մեկը՝ պաշտոնական անվանումներով |
| `meta_publication` | ընթացիկ կամ արխիվային հրապարակման խումբ և ամսաթիվ |
| `meta_item` | փաստաթուղթ կամ HTML տարր և եռալեզու անվանում |
| `meta_file` | եզակի փաստաթուղթ, ստուգման գումար և մշակման վիճակ |
| `meta_item_file` | ֆայլի պատկանելությունը տարրին և լեզվին |
| `meta_sheet` | Excel թերթ կամ աղյուսակ պարունակող PDF էջ |
| `meta_document_text` | PDF էջի կամ DOCX փաստաթղթի դուրս բերված տեքստ |

### Սկզբնական և նորմալացված տվյալներ

| Աղյուսակ | Բովանդակություն |
|---|---|
| `raw_table_cell` | Excel/PDF բոլոր ոչ դատարկ բջիջները՝ սկզբնական և Unicode տեքստ, թիվ, տրամաբանական արժեք, բանաձև, պիտակ |
| `observation` | ցուցանիշի թվային բջիջ՝ կոորդինատներ, տարի/հոսք/չափ/ԱՏԳ ԱԱ կոդ, արժեք և միավոր |
| `dim_label` | ատոմար պիտակ, թարգմանություններ և `translation_method` |
| `dim_context` | տողի կամ սյունի վերնագրերի կարգավորված ուղի երեք լեզվով |
| `dim_context_label` | համատեքստը կազմող պիտակներ՝ սկզբնական հաջորդականությամբ |
| `raw_html_cell` | HTML աղյուսակների բջիջներ՝ `rowspan` և `colspan` |
| `declaration_method_share` | ինքնահայտարարագրման և մաքսային միջնորդի տեսակարար կշիռներ ըստ եռամսյակի |
| `inspection_stat` | զննումների քանակ և տեսակարար կշիռ ըստ եռամսյակի |
| `trade_facilitation_note` | ամսական նշումներ երեք լեզվով |

`observation.observation_id`-ն կայուն է ֆիքսված կարգավորված պատկերի համար։ Բնական այլընտրանքային բանալին է
`(file_id, sheet_index, row_num, col_num)`, որը ուղղակի կապում է `raw_table_cell`-ին։

### Տեղեկատուներ

- `dim_country` — Armstat երկրների կոդեր և հայերեն/ռուսերեն/անգլերեն անվանումներ;
- `dim_country_alias` — երկրների այլ գրություններ՝ կապված կոդերին;
- `dim_hs` — ԱՏԳ ԱԱ 2-, 4- և 10-նիշ կոդեր, հիերարխիա և անվանումներ;
- `dim_hs_section` — ԱՏԳ ԱԱ I–XXI բաժիններ։

Դրանք որոնման և թարգմանության օգնականներ են։ Տեղեկատուից տարբերվող սկզբնական պիտակը ևս պահվում է։

### Ներկայացումներ

| Ներկայացում | Նպատակ |
|---|---|
| `v_observation` | հիմնական եռալեզու փաստ՝ մետատվյալներ, հոսքերի և ապրանքների անվանումներ, համատեքստեր, URL |
| `v_declaration_method_share` | հայտարարագրերի կշիռներ՝ եղանակների եռալեզու անվանումներով |
| `v_inspection_stat` | զննումների տվյալներ՝ հրապարակման տարով |
| `v_sources` | բոլոր փաստաթղթերն ու HTML տարրերը, մետատվյալներ և URL |
| `v_label_translation_coverage` | պիտակների քանակ և լեզվական ծածկույթ |

`v_observation`-ը ներառում է `file_lang`՝ զուգահեռ ARM/RU տարբերակները տարբերակելու համար։ ԱՏԳ ԱԱ անվանումը վերցվում է
ճշգրիտ կոդից, եթե առկա է, իսկ այլ դեպքում ծնող HS4 դիրքից։ Անվան մակարդակը նշված է `hs_name_hy_level`,
`hs_name_ru_level` և `hs_name_en_level` դաշտերում, ուստի ժառանգված անվանումը ճշգրիտ HS10 թարգմանություն չէ։
Տիպավորված HTML ներկայացումներն ու `v_sources`-ը ներառում են `source_url` և՛ ֆայլերի, և՛ HTML տարրերի համար։

## Միավորելու կանոններ

**Մի գումարեք բոլոր տողերը ըստ տարվա։** Նույն ժամանակահատվածը կարող է լինել մի քանի տարբերակում, թերթում և
ընդհանուր ու մանրամասն տողերում։ Սկզբում ընտրեք `item_id` կամ հրապարակում, ուսումնասիրեք `row_en`, `column_en`
և միավորը։ Ընդհանուր շերտը դիտավորյալ բոլոր թվերը գումարվող չի հայտարարում։

- `year`-ը վերնագրից ստացված տվյալների տարին է, ոչ պարտադիր հրապարակման տարին։
- `publication_year`-ը կայքի տարբերակի տարին է։
- `flow`-ը՝ `export`, `import`, `mutual`, `total`; անորոշ դեպքում՝ `NULL`։
- `measure`-ը՝ `quantity`, `value`, `weight`, `share`, `importer_count`։
- `hs_code`-ը տող է և կապվում է `dim_hs.hs_code`-ին․ դրա առկայությունը չի նշանակում, որ տողի ամբողջ համատեքստը
  ապրանքի լրիվ նկարագրություն է։

## Հարցումների օրինակներ

Բացեք բազան `duckdb data/arm_customs_stats.duckdb -readonly` հրամանով կամ Python-ով՝

```python
import duckdb
con = duckdb.connect("data/arm_customs_stats.duckdb", read_only=True)
```

Գտեք ոսկու (7108 դիրք) արժեքները արտահանման ապրանքախմբերի հրապարակումներում (կցուցադրվեն տարբեր տարբերակներ)՝

```sql
SELECT item_id, item_en, year, row_en, column_en,
       value_number, unit_hint, source_url
FROM v_observation
WHERE hs_code = '7108' AND year = 2025 AND type_id = 4
  AND measure = 'value' AND item_en ILIKE '%commodity group%'
ORDER BY item_id, row_num, col_num;
```

Հայտարարագրման եղանակների կշիռների շարքը՝

```sql
SELECT year, quarter, method_en, method_ru, method_hy, share_pct
FROM v_declaration_method_share
ORDER BY year, quarter, method_en;
```

Վերլուծությունից առաջ ստուգեք կրկնվող եռամսյակները՝

```sql
SELECT * FROM qc_duplicate_inspection_period;

SELECT *
FROM v_inspection_stat
WHERE (year, quarter) IN (
    SELECT year, quarter FROM qc_duplicate_inspection_period
)
ORDER BY year, quarter, source_row;
```

Թվից անցեք սկզբնական բջիջին՝

```sql
SELECT c.text_raw, c.text_clean, c.value_number, c.formula,
       s.sheet_name, f.url
FROM observation o
JOIN raw_table_cell c USING (file_id, sheet_index, row_num, col_num)
JOIN meta_sheet s USING (file_id, sheet_index)
JOIN meta_file f USING (file_id)
WHERE o.observation_id = 1;
```

Թարգմանությունների ստուգում՝

```sql
SELECT * FROM v_label_translation_coverage;
SELECT * FROM qc_untranslated_label ORDER BY context_count DESC;
```

Տե՛ս [տվյալների որակը](data_quality.md) և [սպասարկումը](maintenance.md)։
