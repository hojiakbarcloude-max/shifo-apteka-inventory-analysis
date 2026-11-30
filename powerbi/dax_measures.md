# Power BI — DAX o'lchovlari

O'lchovlar uchun alohida jadval yarating: *Home → Enter data*, nomi `_Olchovlar`, bitta
bo'sh ustun. O'lchovlarni qo'shgandan keyin bo'sh ustunni yashiring.

**Qoida:** DAX faqat yig'adi (SUM, DIVIDE). Murakkab mantiq (ABC, 0,55 qoidasi, rejalar)
Python'da qilingan va CSV dan olinadi. Mana nima uchun:
- "Yaroqsizlik yo'qotishi" va "Yo'qotilgan yalpi foyda" to'g'ridan-to'g'ri Python
  natijasi (`yoqotishlar_oylik`) ustidan yig'iladi.
- "Stock-out darajasi" va "Days of cover" `sotuvlar` ning xom summalaridan olinadi.
  Formula Python'dagi bilan aynan bir xil, natijasi ham bir xil (pastdagi Nazorat
  jadvaliga qarang). Bunga sabab: 3-sahifadagi dorixona va oy slicerlari ishlashi uchun
  ko'rsatkich fakt jadvalida bo'lishi kerak.

---

## 1. Majburiy o'lchovlar (TZ, 6-vazifa)

### 1.1 Stock-out darajasi (%)
```dax
Stock-out darajasi (%) =
DIVIDE (
    SUM ( sotuvlar[stockout_kunlari] ),
    COUNTROWS ( sotuvlar ) * 30          -- jami kunlar: har qator = 1 SKU x 1 dorixona x 30 kun
)
```
Format: **Percentage**, 1 kasr.

### 1.2 Yaroqsizlik yo'qotishi (so'm)
```dax
Yaroqsizlik yo'qotishi (so'm) =
-- Tarmoq (x8), oylik o'rtacha. Python: yoqotishlar.csv
DIVIDE (
    SUM ( yoqotishlar_oylik[tarmoq_yaroqsizlik_yoqotishi] ),
    DISTINCTCOUNT ( yoqotishlar_oylik[oy] )
)
```
Format: Whole number, minglik ajratgich bilan. Kartada *Display units → Millions*.

### 1.3 Yo'qotilgan yalpi foyda (so'm)
```dax
Yo'qotilgan yalpi foyda (so'm) =
-- Tarmoq (x8), oylik o'rtacha. Python: daromad x stock-out x 0,55 x 22%
DIVIDE (
    SUM ( yoqotishlar_oylik[tarmoq_yoqotilgan_yalpi_foyda] ),
    DISTINCTCOUNT ( yoqotishlar_oylik[oy] )
)
```

### 1.4 Days of cover
```dax
Days of cover =
-- zaxira / (oylik daromad / 30); ikkalasi ham tanlangan oylar bo'yicha o'rtacha
VAR Oylar        = DISTINCTCOUNT ( sotuvlar[oy] )
VAR OrtachaZaxira = DIVIDE ( SUM ( sotuvlar[zaxira_qiymati] ), Oylar )
VAR OylikDaromad  = DIVIDE ( SUM ( sotuvlar[daromad] ), Oylar )
RETURN
    DIVIDE ( OrtachaZaxira, OylikDaromad / 30 )
```
Format: Decimal number, 1 kasr, birligi "kun".

---

## 2. Yordamchi o'lchovlar

```dax
Masshtab = 120 / 15            -- namuna (15 dorixona) -> tarmoq (120)
```

```dax
Oylik daromad (tarmoq) =
DIVIDE ( SUM ( sotuvlar[daromad] ), DISTINCTCOUNT ( sotuvlar[oy] ) ) * [Masshtab]
```

```dax
Zaxira (tarmoq) =
DIVIDE ( SUM ( sotuvlar[zaxira_qiymati] ), DISTINCTCOUNT ( sotuvlar[oy] ) ) * [Masshtab]
```

```dax
Xizmat darajasi (%) = 1 - [Stock-out darajasi (%)]
```

```dax
Jami yo'qotish (so'm) = [Yaroqsizlik yo'qotishi (so'm)] + [Yo'qotilgan yalpi foyda (so'm)]
```

```dax
Ko'rinmas yo'qotish ulushi =
-- jami yo'qotishning qancha qismi hisobotda ko'rinmaydi (stock-out)
DIVIDE ( [Yo'qotilgan yalpi foyda (so'm)], [Jami yo'qotish (so'm)] )
```

```dax
Daromad (namuna) = SUM ( sotuvlar[daromad] )      -- 3-sahifa: dorixona reytingi
```

```dax
Dorixona reytingi =
RANKX ( ALL ( dim_dorixona ), [Daromad (namuna)], , DESC, DENSE )
```

```dax
Daromad ulushi = DIVIDE ( SUM ( abc_sinf[daromad_ulushi_pct] ), 100 )   -- Python ABC
Zaxira ulushi  = DIVIDE ( SUM ( abc_sinf[zaxira_ulushi_pct] ), 100 )    -- Python ABC
```
Ikkalasini ham *Percentage* formatida qo'ying.

```dax
Reja: oylik sof natija =
CALCULATE ( SUM ( rejalar[oylik_sof_natija] ), rejalar[sinf] = "Jami" )

Reja: bo'shaydigan naqd pul =
CALCULATE ( SUM ( rejalar[bosh_naqd_pul] ), rejalar[sinf] = "Jami" )

Reja: oylik jami yo'qotish =
CALCULATE ( SUM ( rejalar[oylik_jami_yoqotish] ), rejalar[sinf] = "Jami" )
```

```dax
Oylik natija rangi =
-- shartli format uchun: yaxshi = yashil, yomon = qizil
IF ( [Reja: oylik sof natija] >= 0, "#0CA30C", "#D03B3B" )
```

---

## 3. Nazorat: DAX Python bilan bir xil chiqishi kerak

Dashboardni yig'gach, filtrsiz holatda quyidagi qiymatlarni tekshiring (`Card` yoki
`Table` vizuali bilan). Qiymat farq qilsa, sabab odatda o'nlik ajratgichda (`"en-US"`)
yoki bog'lanishlarda bo'ladi.

| O'lchov | Filtr | Kutilgan (Python) |
|---|---|---|
| Oylik daromad (tarmoq) | — | 42 000 mln |
| Zaxira (tarmoq) | — | 18 600 mln |
| Stock-out darajasi (%) | — / A / B / C | 8,3% / 18,2% / 8,9% / 3,9% |
| Days of cover | — / A / B / C | 13,3 / 5,7 / 22,4 / 94,4 kun |
| Yaroqsizlik yo'qotishi (so'm) | — / A / B / C | 552 / 25 / 87 / 439 mln |
| Yo'qotilgan yalpi foyda (so'm) | — / A / B / C | 806 / 717 / 78 / 11 mln |
| Days of cover | har bir dorixona | `kpi_dorixona[days_of_cover]` bilan bir xil (13,1–13,6) |
| Reja: oylik sof natija | reja = Moliya / Muqobil | −296 / +553 mln |

> Umumiy stock-out 8,3%. Bu kunlar bo'yicha o'rtacha, KPI jadvali bilan bir xil.
> `yoqotishlar.csv` dagi "Jami" qatorida esa 15,9% turadi, chunki u daromad bo'yicha
> tortilgan. Dashboardda 8,3% ko'rsatiladi, 15,9% ni ishlatmang.
