# Power BI — Data model

> **Tayyor model:** bu hujjatdagi hamma narsa `powerbi/pbip/Shifo_Apteka.pbip` da allaqachon
> qurilgan (`python powerbi/build_pbip.py`). Uni Desktop'da oching, `ProjectPath` ni
> tekshiring, **Refresh** bosing (SQL Server uchun: Windows → *Use my current credentials*).
> Model Power BI dvigatelida yangilanib tekshirilgan: barcha jadvallar yuklanadi, o'lchovlar
> Python natijalariga mos. Quyidagi qadamlar modelni qo'lda yig'moqchi bo'lsangiz yoki
> u qanday tuzilganini tushuntirish uchun. `.pbix` kerak bo'lsa: *File → Save as*.

## 1. Tamoyil

| Qatlam | Manba | Power BI nima qiladi |
|---|---|---|
| Xom fakt | SQL Server `ShifoApteka.dbo.sotuvlar` | Oddiy yig'indi va filtrlash (SUM, COUNT) |
| Tahlil natijalari | Python `data/results/*.csv` | Faqat ko'rsatadi, **qayta hisoblamaydi** |

ABC sinflari, yo'qotishlar va rejalar faqat Python CSV laridan olinadi. DAX o'lchovlari
faqat oddiy agregatsiya. Ular Python natijasini slicer bilan ishlaydigan qilib ko'rsatadi
(qarang: `dax_measures.md`, "Nazorat" bo'limi).

**Masshtab:** `sotuvlar` da 15 dorixonalik namuna bor. 1-sahifadagi pul kartalari
tarmoq uchun (×8), 3-sahifadagi dorixonalar esa namuna qiymatida. Har bir vizual
sarlavhasida qaysi biri ekanini yozing.

## 2. Parametr

*Home → Transform data → Manage Parameters → New*

| Nomi | Turi | Qiymati |
|---|---|---|
| `ProjectPath` | Text | `C:\Users\Asus\Desktop\CLOUDE_PRO\PROJECT_6\Shifo_Apteka` |

GitHub'dan olgan odam faqat shu parametrni o'zgartiradi.

## 3. Jadvallar (Power Query M)

Har biri uchun: *Home → New Source → Blank Query → Advanced Editor*, kodni qo'ying,
so'ng jadvalni nomlang.

> **Muhim (o'nlik ajratgich):** CSV larda o'nlik nuqta bilan yozilgan (`18.2`). Windows
> tili rus yoki o'zbek bo'lsa, Power BI `18.2` ni noto'g'ri o'qiydi. Shuning uchun quyidagi
> kodlarda turlar har doim `"en-US"` madaniyati bilan beriladi.

### 3.1 `sotuvlar` — SQL Server (Import)

```m
let
    Source   = Sql.Database("localhost", "ShifoApteka"),
    sotuvlar = Source{[Schema = "dbo", Item = "sotuvlar"]}[Data],
    Typed    = Table.TransformColumnTypes(sotuvlar, {
        {"oy", type date}, {"daromad", Int64.Type}, {"zaxira_qiymati", Int64.Type},
        {"stockout_kunlari", Int64.Type}, {"yaroqsizlik_summasi", Int64.Type}})
in
    Typed
```
Ulanishda: *Windows authentication*, rejim **Import**.

### 3.2 CSV o'qish uchun yordamchi funksiya `fnCsv`

```m
(fileName as text) as table =>
let
    Source = Csv.Document(
        File.Contents(ProjectPath & "\data\results\" & fileName),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true])
in
    Headers
```

### 3.3 `kpi_dorixona` — kpi_natijalar.csv dan dorixona kesimi

```m
let
    Source = fnCsv("kpi_natijalar.csv"),
    Rows   = Table.SelectRows(Source, each [kesim] = "dorixona"),
    Renamed = Table.RenameColumns(Rows, {{"guruh", "dorixona_id"}}),
    Removed = Table.RemoveColumns(Renamed, {"kesim", "tarmoq_oylik_daromad",
                "tarmoq_ortacha_zaxira", "tarmoq_yaroqsizlik_oylik"}),
    Typed  = Table.TransformColumnTypes(Removed, {
        {"yillik_daromad", type number}, {"ortacha_zaxira", type number},
        {"stockout_darajasi_pct", type number}, {"xizmat_darajasi_pct", type number},
        {"yaroqsizlik_darajasi_pct", type number}, {"yaroqsizlik_yoqotishi_oylik", type number},
        {"zaxira_aylanmasi", type number}, {"days_of_cover", type number}}, "en-US")
in
    Typed
```

### 3.4 `kpi_sinf` — umumiy va sinf kesimi

```m
let
    Source = fnCsv("kpi_natijalar.csv"),
    Rows   = Table.SelectRows(Source, each [kesim] <> "dorixona"),
    Typed  = Table.TransformColumnTypes(Rows, {
        {"yillik_daromad", type number}, {"ortacha_zaxira", type number},
        {"stockout_darajasi_pct", type number}, {"xizmat_darajasi_pct", type number},
        {"yaroqsizlik_darajasi_pct", type number}, {"yaroqsizlik_yoqotishi_oylik", type number},
        {"zaxira_aylanmasi", type number}, {"days_of_cover", type number},
        {"tarmoq_oylik_daromad", type number}, {"tarmoq_ortacha_zaxira", type number},
        {"tarmoq_yaroqsizlik_oylik", type number}}, "en-US")
in
    Typed
```

### 3.5 `abc_sku` va `abc_sinf`

```m
// abc_sku
let
    Source = fnCsv("abc_natijalar.csv"),
    Typed  = Table.TransformColumnTypes(Source, {
        {"reyting", Int64.Type}, {"yillik_daromad", type number}, {"ortacha_zaxira", type number},
        {"stockout_kunlari", Int64.Type}, {"jami_kunlar", Int64.Type},
        {"yillik_yaroqsizlik", type number}, {"daromad_ulushi_pct", type number},
        {"zaxira_ulushi_pct", type number}, {"kumulyativ_daromad", type number},
        {"kumulyativ_pct", type number}, {"mos", type logical}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"abc_sinf", "sinf"}})
in
    Renamed
```

```m
// abc_sinf
let
    Source = fnCsv("abc_sinf_xulosa.csv"),
    Typed  = Table.TransformColumnTypes(Source, {
        {"sku_soni", Int64.Type}, {"sku_ulushi_pct", type number},
        {"daromad_ulushi_pct", type number}, {"zaxira_ulushi_pct", type number},
        {"stockout_darajasi_pct", type number}, {"yaroqsizlik_darajasi_pct", type number},
        {"days_of_cover", type number}, {"zaxira_daromad_nisbati", type number}}, "en-US")
in
    Typed
```

### 3.6 `yoqotishlar_oylik` va `yoqotishlar_xulosa`

`yoqotishlar.csv` da oylik qatorlar (`2025-01` …) va agregat qatorlar (`Yillik`,
`Oylik o'rtacha`) birga turadi. Ularni ikki jadvalga ajratamiz, aks holda SUM
ikki marta sanaydi.

```m
// yoqotishlar_oylik — faqat oylar va faqat A/B/C (Jami qatorlari olib tashlanadi)
let
    Source = fnCsv("yoqotishlar.csv"),
    Rows   = Table.SelectRows(Source, each Text.StartsWith([davr], "20") and [sinf] <> "Jami"),
    AddOy  = Table.AddColumn(Rows, "oy", each Date.FromText([davr] & "-01", "en-US"), type date),
    Typed  = Table.TransformColumnTypes(AddOy, {
        {"daromad", type number}, {"zaxira_qiymati", type number},
        {"stockout_darajasi_pct", type number}, {"yaroqsizlik_yoqotishi", type number},
        {"yoqotilgan_sotuv", type number}, {"yoqotilgan_yalpi_foyda", type number},
        {"jami_yoqotish", type number}, {"tarmoq_yaroqsizlik_yoqotishi", type number},
        {"tarmoq_yoqotilgan_yalpi_foyda", type number}, {"tarmoq_jami_yoqotish", type number}},
        "en-US")
in
    Typed
```

```m
// yoqotishlar_xulosa — Yillik va Oylik o'rtacha qatorlari (jadval vizuali uchun)
let
    Source = fnCsv("yoqotishlar.csv"),
    Rows   = Table.SelectRows(Source, each not Text.StartsWith([davr], "20")),
    Typed  = Table.TransformColumnTypes(Rows, {
        {"daromad", type number}, {"zaxira_qiymati", type number},
        {"stockout_darajasi_pct", type number}, {"yaroqsizlik_yoqotishi", type number},
        {"yoqotilgan_sotuv", type number}, {"yoqotilgan_yalpi_foyda", type number},
        {"jami_yoqotish", type number}, {"tarmoq_yaroqsizlik_yoqotishi", type number},
        {"tarmoq_yoqotilgan_yalpi_foyda", type number}, {"tarmoq_jami_yoqotish", type number}},
        "en-US")
in
    Typed
```

### 3.7 `rejalar`

```m
let
    Source = fnCsv("rejalar_taqqoslash.csv"),
    Typed  = Table.TransformColumnTypes(Source, {
        {"zaxira_ozgarishi_pct", type number}, {"zaxira_qiymati", type number},
        {"bosh_naqd_pul", type number}, {"stockout_darajasi_pct", type number},
        {"oylik_yaroqsizlik_yoqotishi", type number}, {"oylik_stockout_yoqotishi", type number},
        {"chegaralangan_oylar", Int64.Type}, {"oylik_jami_yoqotish", type number},
        {"oylik_sof_natija", type number}, {"naqd_pul_qoplash_oylari", type number}}, "en-US")
in
    Typed
```

### 3.8 O'lchov (dimension) jadvallari

```m
// dim_sinf
let
    Source = #table(type table [sinf = text, sinf_nomi = text, tartib = Int64.Type], {
        {"A", "A — asosiy daromad", 1},
        {"B", "B — o'rta", 2},
        {"C", "C — kam aylanadigan", 3}})
in
    Source
```

```m
// dim_oy
let
    Source = List.Generate(() => #date(2025, 1, 1), each _ <= #date(2025, 12, 1),
                           each Date.AddMonths(_, 1)),
    Table  = Table.FromList(Source, Splitter.SplitByNothing(), {"oy"}),
    Typed  = Table.TransformColumnTypes(Table, {{"oy", type date}}),
    Name   = Table.AddColumn(Typed, "oy_nomi", each Date.ToText([oy], "MMM yyyy", "en-US"), type text),
    Num    = Table.AddColumn(Name, "oy_raqam", each Date.Month([oy]), Int64.Type)
in
    Num
```
`dim_oy[oy_nomi]` → *Column tools → Sort by column → oy_raqam*.

```m
// dim_dorixona
let
    Source = Table.Distinct(Table.SelectColumns(sotuvlar, {"dorixona_id"}))
in
    Source
```

`ProjectPath` va `fnCsv` dan boshqa barcha so'rovlar *Enable load* holatida bo'ladi.

## 4. Bog'lanishlar (Model view)

Hammasi **1 → ko'p (*)**, filtr yo'nalishi **Single** (o'lchovdan faktga).

| Bir tomoni | Ko'p tomoni | Izoh |
|---|---|---|
| `dim_sinf[sinf]` | `sotuvlar[sinf]` | |
| `dim_sinf[sinf]` | `abc_sinf[sinf]` | 1:1 ham bo'lishi mumkin, lekin 1:* qoldiring |
| `dim_sinf[sinf]` | `abc_sku[sinf]` | |
| `dim_sinf[sinf]` | `yoqotishlar_oylik[sinf]` | |
| `dim_oy[oy]` | `sotuvlar[oy]` | |
| `dim_oy[oy]` | `yoqotishlar_oylik[oy]` | |
| `dim_dorixona[dorixona_id]` | `sotuvlar[dorixona_id]` | |
| `dim_dorixona[dorixona_id]` | `kpi_dorixona[dorixona_id]` | |

`kpi_sinf`, `yoqotishlar_xulosa` va `rejalar` bog'lanmaydi. Ular tayyor xulosa
jadvallari va o'z ustunlari bilan filtrlanadi (`kesim`, `davr`, `reja`). `rejalar`
dagi `Jami` qatori `dim_sinf` da yo'q, shuning uchun bog'lanish qo'yilmaydi.

```
                 dim_oy ─────────┐
                   │             │
dim_dorixona ── sotuvlar ── dim_sinf ── abc_sinf
     │                        │   └──── abc_sku
kpi_dorixona          yoqotishlar_oylik ── (dim_oy)

Bog'lanmagan: kpi_sinf · yoqotishlar_xulosa · rejalar
```

## 5. Formatlash

- Barcha `*_pct` ustunlari: *Format → Decimal number*, 1 kasr. Ular allaqachon
  foizda (18.2 = 18,2%), shuning uchun `%` formatini **qo'ymang**, aks holda 1820% chiqadi.
- So'm ustunlari: *Whole number*, minglik ajratgich bilan. Kartalarda *Display units → Billions/Millions*.
- `dim_sinf[sinf]`: *Sort by column → tartib*. Vizual o'qlarida har doim `dim_sinf[sinf]`
  ishlating (fakt jadvalidagi `sinf` emas), shunda tartib A → B → C bo'ladi.
