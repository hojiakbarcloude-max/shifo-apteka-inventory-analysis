# Power BI — Dashboard qo'llanmasi

Bu qo'llanma `data_model.md` (model) va `dax_measures.md` (o'lchovlar) tayyor
bo'lgandan keyin bajariladi. Natija: 3 sahifali `powerbi/Shifo_Apteka.pbix` va
uning PDF eksporti.

## 0. Tayyorgarlik

1. `python python/generate_data.py`, keyin SQL skript, keyin
   `python python/shifo_apteka_analysis.py`. Shu tartibda ishga tushiring, shunda
   CSV lar yangi bo'ladi.
2. `powerbi/pbip/Shifo_Apteka.pbip` ni oching va **Refresh** bosing. Model, bog'lanishlar
   va o'lchovlar tayyor, sahifalar (Umumiy manzara, ABC sinflari, Dorixonalar) bo'sh.
3. Power BI Desktop → *View → Themes → Browse for themes* → `powerbi/shifo_theme.json`.
4. *View → Page view → Fit to page*, sahifa o'lchami **16:9** (1280 × 720).

**Ranglar ma'nosi (butun dashboardda, hisobot va taqdimotda bir xil).** Bitta
vizualda birga keladigan juftliklar rang ko'rligi tekshiruvidan o'tgan. Och yashil
rangning kontrasti past, shuning uchun u ishlatilgan har bir vizualda data label
yoqilgan bo'lishi shart.

| Rang | Hex | Ma'nosi |
|---|---|---|
| Ko'k | `#2A78D6` | Daromad |
| Yashil | `#1BAF7A` | Zaxira |
| To'q sariq | `#EB6834` | Yaroqsizlik (ko'rinadigan yo'qotish) |
| Binafsha | `#6250D6` | Stock-out (ko'rinmas yo'qotish) |
| Yashil (status) | `#0CA30C` | Yaxshi natija (+) |
| Qizil (status) | `#D03B3B` | Yomon natija (−) |

Har bir sahifaning tepasida bir xil sarlavha qatori bo'ladi: chapda sahifa nomi,
o'ngda kichik matn "Namuna: 15 dorixona · Tarmoq: 120 (×8) · 2025".

---

## 1-sahifa — Umumiy manzara (Bosh direktor uchun)

**Maqsad:** 10 soniyada javob olish: "zaxira qayerda ortiqcha, qayerda kam va
qaysi reja yaxshi".

| # | Vizual | Maydonlar | Sozlash |
|---|---|---|---|
| 1 | **Text box** (to'liq kenglik) | Bir jumlali javob (7-vazifa) | 14 pt, qalin |
| 2 | **Card** ×4 | `Oylik daromad (tarmoq)`, `Zaxira (tarmoq)`, `Yaroqsizlik yo'qotishi (so'm)`, `Yo'qotilgan yalpi foyda (so'm)` | Display units: Billions (1–2) va Millions (3–4). 3-karta to'q sariq, 4-karta binafsha. 4-kartaning izohi: "hisobotda ko'rinmaydi" |
| 3 | **Line chart** | X: `dim_oy[oy_nomi]`; Y: `Oylik daromad (tarmoq)` | Sarlavha: "Oylik daromad, tarmoq" |
| 4 | **Clustered column** | X: `dim_oy[oy_nomi]`; Y: `Yaroqsizlik yo'qotishi (so'm)`, `Yo'qotilgan yalpi foyda (so'm)` | Ranglar: to'q sariq / binafsha. Sarlavha: "Ikki yo'qotish — har oy" |
| 5 | **Clustered bar** | Y: `rejalar[reja]`; X: `Reja: oylik sof natija` | Filtr: `rejalar[reja]` ≠ "Hozirgi holat". Shartli rang → `Oylik natija rangi`. Data labels yoqiq |
| 6 | **Table** | `rejalar[reja]`, `Reja: bo'shaydigan naqd pul`, `Reja: oylik jami yo'qotish`, `Reja: oylik sof natija` | Visual filter: `rejalar[sinf]` = "Jami" |
| 7 | **Slicer** | `dim_oy[oy_nomi]` | Dropdown, yuqori o'ng burchakda |

Joylashuv (12 ustunli to'r):
```
┌──────────────────── 1. Bir jumlali javob ────────────────────┐
├── 2a ──┬── 2b ──┬── 2c (to'q sariq) ┬ 2d (binafsha) ──┤  7 slicer │
├────── 3. Daromad dinamikasi ──────┬──── 5. Ikki reja (bar) ───┤
├────── 4. Ikki yo'qotish oyma-oy ──┼──── 6. Rejalar jadvali ───┤
└───────────────────────────────────┴───────────────────────────┘
```

---

## 2-sahifa — ABC sinflari (Tijorat bo'limi uchun)

**Asosiy vizual (TZ talabi):** daromad ulushi va zaxira ulushi bitta vizualda.
Rahbar uni tushuntirishsiz tushunishi kerak.

| # | Vizual | Maydonlar | Sozlash |
|---|---|---|---|
| 1 | **Clustered bar** (sahifaning chap yarmi) | Y: `dim_sinf[sinf_nomi]`; X: `Daromad ulushi`, `Zaxira ulushi` | Ranglar: daromad `#2A78D6`, zaxira `#1BAF7A`. Data labels: 0 kasrli %. Sarlavha: **"A daromadning 78% ini beradi, lekin zaxiraning 33% ini oladi. C esa 5% beradi va 38% oladi"** |
| 2 | **Clustered column** | X: `dim_sinf[sinf]`; Y: `Stock-out darajasi (%)` | Binafsha. Sarlavha: "Qayerda tovar tugaydi" |
| 3 | **Clustered column** | X: `dim_sinf[sinf]`; Y: `abc_sinf[yaroqsizlik_darajasi_pct]` (Sum) | To'q sariq. Sarlavha: "Qayerda tovar buziladi, %" |
| 4 | **Clustered column** | X: `dim_sinf[sinf]`; Y: `Days of cover` | Sarlavha: "Zaxira necha kunga yetadi" (5,7 / 22 / 94) |
| 5 | **Table** | `abc_sinf`: sinf, sku_soni, sku_ulushi_pct, daromad_ulushi_pct, zaxira_ulushi_pct, stockout_darajasi_pct, yaroqsizlik_darajasi_pct, zaxira_daromad_nisbati | `zaxira_daromad_nisbati` ga shartli rang: >1 to'q sariq (ortiqcha), <1 binafsha (yetishmaydi) |
| 6 | **Line and clustered column** (Pareto, ixtiyoriy) | X: `abc_sku[sku_id]` (`reyting` bo'yicha tartib); Column: `yillik_daromad`; Line: `kumulyativ_pct` | Ustun rangi `sinf` bo'yicha. *Analytics → Constant line* 80 va 95 |
| 7 | **Slicer** | `dim_oy[oy_nomi]` | 2–4-vizuallarga ta'sir qiladi (1, 5, 6 yillik Python natijasi) |

```
┌────────────────────────────┬──── 2. Stock-out ────┐
│  1. Daromad ulushi vs      ├──── 3. Yaroqsizlik ──┤
│     zaxira ulushi (asosiy) ├──── 4. Days of cover ┤
├────────────────────────────┴──────────────────────┤
│  5. ABC jadvali            │  6. Pareto           │
└───────────────────────────────────────────────────┘
```

---

## 3-sahifa — Dorixonalar (Operatsion bo'lim uchun)

Bu sahifadagi so'm qiymatlari **namuna** (bitta dorixona), ×8 qilinmaydi.

| # | Vizual | Maydonlar | Sozlash |
|---|---|---|---|
| 1 | **Clustered bar** | Y: `dim_dorixona[dorixona_id]`; X: `Daromad (namuna)` | Kamayish tartibida. Sarlavha: "Dorixonalar reytingi — yillik daromad" |
| 2 | **Table** "Eng yaxshi 5" | `dorixona_id`, `Dorixona reytingi`, `Daromad (namuna)`, `Days of cover`, `Stock-out darajasi (%)` | Filter: `dorixona_id` → *Top N* = 5, *Top*, by `Daromad (namuna)` |
| 3 | **Table** "Eng past 5" | Xuddi shunday | *Top N* = 5, **Bottom** |
| 4 | **Clustered bar** | Y: `dorixona_id`; X: `Days of cover` | *Analytics → Average line*. Sarlavha: "Days of cover — dorixona bo'yicha" |
| 5 | **Clustered bar** | Y: `dorixona_id`; X: `Stock-out darajasi (%)` | Binafsha, o'rtacha chizig'i bilan |
| 6 | **Matrix** (ixtiyoriy) | Qator: `dorixona_id`; Ustun: `dim_sinf[sinf]`; Qiymat: `Days of cover` | Qizil→yashil fon rangi (background color scale). Bu yerda C sinf har bir dorixonada ~90+ kun, A esa ~6 kun ko'rinadi |
| 7 | **Slicer** ×2 | `dim_oy[oy_nomi]`, `dim_sinf[sinf]` | |

> **Ochiq izoh:** namunaviy ma'lumotda dorixonalar bir xil mahsulot tarkibiga ega,
> faqat hajmi bilan farq qiladi. Shuning uchun umumiy days of cover (13,1–13,6 kun)
> va stock-out (7,9–8,5%) dorixonalar o'rtasida deyarli bir xil. 6-matritsa bu
> sahifaning asosiy xulosasini ko'rsatadi: muammo dorixonada emas, **sinfda**. Har bir
> dorixonada C sinf ortiqcha, A sinf esa yetishmaydi. Buni sahifaga kichik matn
> sifatida yozing.

---

## 4. Yakunlash va eksport

1. *File → Save as* → `powerbi/Shifo_Apteka.pbix`.
2. `dax_measures.md` dagi **Nazorat** jadvalini tekshiring: barcha qiymatlar mos
   kelishi kerak.
3. *File → Export → Export to PDF* → `powerbi/Shifo_Apteka_dashboard.pdf`.
4. Har bir sahifaning skrinshotini `powerbi/screenshots/` ga saqlang (README va
   GitHub uchun).

## 5. Himoyada tez-tez beriladigan savollar

- **"Nega Power BI'da hisoblamadingiz?"** TZ shunday talab qiladi: Power BI faqat
  ko'rsatadi. Yo'qotishlar va rejalar Python CSV laridan olinadi. 4 ta majburiy
  o'lchov esa oddiy yig'indi, ular Python bilan aynan bir xil natija beradi.
- **"Nega daromad 42 mlrd, jadvalda esa 5,25?"** SQL jadvalida 15 dorixonalik
  namuna bor. 1-sahifadagi kartalar tarmoqqa (×8) ekstrapolyatsiya qilingan.
- **"Bekzodning e'tirozi qayerda ko'rinadi?"** 1-sahifadagi 4-karta (806 mln, ko'rinmas
  yo'qotish) va 2-sahifadagi stock-out grafigi (A = 18%).
