# Shifo Apteka — texnik hujjat

Bu hujjat loyiha **qanday** qurilganini va **nima uchun** shunday qilinganini yozadi.
Biznes natijalari: [business_analysis.md](business_analysis.md).

## 1. Bosqichlar va fayllar

| # | Bosqich | Fayl | Kiradi | Chiqadi |
|---|---|---|---|---|
| 0 | Ma'lumot yaratish | `python/generate_data.py` | TZ parametrlari | `data/raw/sotuvlar.csv` |
| 1 | SQL | `sql/shifo_apteka.sql` | `sotuvlar.csv` | `dbo.sotuvlar`, 3 view |
| 2 | KPI | `python/shifo_apteka_analysis.py` | `v_sinf_oylik`, `v_dorixona_yillik` | `kpi_natijalar.csv` |
| 3 | ABC | ″ | `v_sku_yillik` | `abc_natijalar.csv`, `abc_sinf_xulosa.csv` |
| 4 | Ikki yo'qotish | ″ | `v_sinf_oylik` | `yoqotishlar.csv` |
| 5 | Ikki reja | ″ | 4-bosqichning oylik yo'qotishlari | `rejalar_taqqoslash.csv` |
| 6 | Power BI | `powerbi/*.md` | `dbo.sotuvlar` + natija CSV lari | dashboard (Desktop'da yig'iladi) |
| 7 | Qaror | `docs/business_analysis.md` | natijalar | hisobot, taqdimot |
| — | Hujjatlar | `python/make_report_assets.py`, `reports/build/*.js` | natija CSV lari | `reports/*` |

## 2. Bosqich 0 — ma'lumot yaratish

**Hajm:** 15 dorixona × 60 SKU × 12 oy (2025) = 10 800 qator, `SEED = 42`.

| Ustun | Turi | Qanday yaratiladi |
|---|---|---|
| `dorixona_id` | `D01`…`D15` | Hajm koeffitsienti 1,0 dan 3,0 gacha teng qadamda, aralashtirilgan |
| `sku_id` | `SKU001`…`SKU060` | Raqamlar aralashtirilgan, sinfni id'dan bilib bo'lmaydi |
| `sinf` | A/B/C | 12 / 18 / 30 SKU |
| `oy` | sana (oyning 1-kuni) | 2025-01 … 2025-12 |
| `daromad` | so'm | SKU ulushi × dorixona hajmi × mavsumiylik × lognormal shovqin (σ = 0,10) |
| `zaxira_qiymati` | so'm, oy oxiri | Sinf zaxirasi SKU larga √(daromad ulushi) bo'yicha taqsimlanadi × dorixona hajmi × shovqin (σ = 0,08) |
| `stockout_kunlari` | 0–30 | Binomial(30, sinfning stock-out darajasi) |
| `yaroqsizlik_summasi` | so'm | zaxira × sinfning yaroqsizlik darajasi × shovqin (σ = 0,15) |

Shovqindan keyin kalibrlash: jami daromad va har sinfning zaxirasi maqsad summaga aniq
tenglashtiriladi.

### Qabul qilingan qarorlar

1. **15 va 120 dorixona.** 42 mlrd daromad va 18,6 mlrd zaxira butun tarmoq uchun berilgan.
   Namunaga uning 1/8 qismi beriladi (`NETWORK_SCALE = 120/15 = 8`): oyiga 5,25 mlrd
   daromad va 2,325 mlrd zaxira. 15 ta dorixonaga 42 mlrd yozish ularni "tarmoq"
   qilib ko'rsatgan bo'lardi. Tarmoq summalari faqat umumiy va sinf kesimida ×8 qilinadi,
   bitta dorixona uchun bu ma'nosiz.
2. **Sinf ulushlari 77,5 / 17,2 / 5,3%.** Agar A aniq 76% bo'lsa, 13-SKU qo'shilganda
   kumulyativ ~77% chiqadi, bu 80% dan kichik, ya'ni u ham A bo'lib qoladi. SKU ulushlari
   chegaralar atrofida zaxira qoldirib qurilgan: kumulyativ ulush 12-SKU da 77,5%,
   13-SKU da 80,5%, 30-SKU da 94,7%, 31-SKU da 95,2%. Natija: ABC tahlili 60/60 SKU
   ni to'g'ri sinflaydi.
3. **Sinf ichida zaxira √ bo'yicha taqsimlanadi.** Sekin sotiladigan SKU ham javonda
   minimal zaxira talab qiladi, shuning uchun zaxira daromadga to'liq proporsional emas.
4. **Yengil mavsumiylik** (±6%, yanvarda eng yuqori). Bu biznes qoidasi emas, faqat
   dinamika grafigi uchun realistik shakl. Hech qaysi hisob-kitobga ta'sir qilmaydi.
5. **Dorixonalar faqat hajmi bilan farq qiladi.** TZ dorixonalar o'rtasida mahsulot tarkibi
   yoki zaxira boshqaruvi bo'yicha farq so'ramaydi, shuning uchun bunday qoida qo'shilmadi.
   Natija: dorixonalarning days of cover qiymati deyarli bir xil (13,1–13,6 kun).

### Validatsiya (23 tekshiruv, `validate()`)

10 800 qator · 15/60/12 · null yo'q · `(dorixona, sku, oy)` takrorlanmaydi · manfiy
qiymat yo'q · stock-out 0–30 · har SKU bitta sinfda · 12/18/30 · tarmoq daromadi
42 mlrd · zaxira 18,6 mlrd · eng katta/eng kichik dorixona 2,7–3,3× · har sinf uchun
daromad ulushi ±3 p.p., stock-out ±1 p.p., yaroqsizlik ±0,2 p.p. · 80/95 ABC `sinf`
ustuniga mos.

## 3. Bosqich 1 — SQL Server

- `CREATE TABLE dbo.sotuvlar`: `PRIMARY KEY (dorixona_id, sku_id, oy)` takrorni,
  `CHECK` cheklovlari manfiy summa va 30 kundan ortiq stock-out'ni bazaga kiritmaydi.
- `BULK INSERT` (`FORMAT = 'CSV'`, UTF-8). Fayl yo'li skriptda to'g'ridan-to'g'ri yozilgan,
  boshqa kompyuterda uni o'zgartirish kerak. SQL Server xizmati faylni o'qiy olishi shart.
- Skript qayta ishga tushirilsa ham bir xil ishlaydi (`DROP ... IF EXISTS`).
- 4 ta so'rov: jami daromad; sinf bo'yicha daromad, zaxira va ulushlar; dorixona
  reytingi; oylar dinamikasi.

| View | Daraja | Ustunlar | TZ dan farqi |
|---|---|---|---|
| `v_sinf_oylik` | sinf × oy (36) | sinf, oy, daromad, zaxira_qiymati, stockout_kunlari, yaroqsizlik_summasi, **qator_soni** | `qator_soni` stock-out maxraji uchun (jami kunlar = qator × 30) |
| `v_sku_yillik` | SKU (60) | sku_id, sinf, yillik_daromad, ortacha_zaxira, **stockout_kunlari, jami_kunlar, yillik_yaroqsizlik** | ABC sinflari bo'yicha stock-out va yaroqsizlik uchun |
| `v_dorixona_yillik` | dorixona (15) | dorixona_id, yillik_daromad, ortacha_zaxira, stockout_kunlari, jami_kunlar, yillik_yaroqsizlik | **Qo'shimcha view**: dorixona kesimidagi KPI uchun. Bu ma'lumot ham CSV'dan emas, SQL'dan olinadi |

`ortacha_zaxira` = oylik zaxira yig'indisi ÷ oylar soni. Bu bitta oyda shu SKU yoki
dorixonada turgan zaxira, aylanma va days of cover uchun to'g'ri maxraj.

## 4. Bosqich 2–5 — Python

**Ma'lumot manbasi:** `load_views()` funksiyasi `pyodbc` + `pd.read_sql()` bilan ishlaydi.
Har muvaffaqiyatli o'qishdan keyin view nusxasi `data/processed/` ga yoziladi. Ulanish
bo'lmasa, skript shu nusxalardan o'qiydi, bu TZ ruxsat bergan zaxira yo'l. `sotuvlar.csv`
tahlilda hech qachon ochilmaydi.

### KPI funksiyalari (har biri DataFrame oladi, Series qaytaradi)

| Funksiya | Formula |
|---|---|
| `stockout_darajasi` | stockout_kunlari ÷ jami_kunlar × 100 |
| `xizmat_darajasi` | 100 − stock-out darajasi |
| `yaroqsizlik_yoqotishi` | o'rtacha zaxira × yaroqsizlik darajasi (oylik, so'm) |
| `zaxira_aylanmasi` | yillik daromad ÷ o'rtacha zaxira (TZ bo'yicha daromad, tannarx emas) |
| `days_of_cover` | o'rtacha zaxira ÷ (oylik daromad ÷ 30) |

Barcha kesimlar `to_kpi_base()` yordamida bir xil shaklga keltiriladi, shuning uchun
umumiy, sinf va dorixona kesimlari bitta funksiyalar to'plami bilan hisoblanadi.

### ABC (`abc_analysis`)
SKU lar yillik daromad bo'yicha kamayish tartibida saralanadi. Sinf **shu SKU qo'shilgandan
keyingi** kumulyativ ulush bo'yicha beriladi: ≤ 80% → A, ≤ 95% → B, qolgani → C.
`mos` ustuni hisoblangan sinfni datasetdagi `sinf` bilan solishtiradi.

### Ikki yo'qotish (`monthly_losses`, `losses_table`)
- Yaroqsizlik = `yaroqsizlik_yoqotishi()` (har sinf-oy uchun).
- Yo'qotilgan yalpi foyda = daromad × stock-out **ulushi** × 0,55 × 22%
  (`yoqotilgan_yalpi_foyda()`, stock-out 0,18 ko'rinishida beriladi, 18 emas).
- Har bir sinf-oy uchun hisoblanadi, keyin "Jami", "Yillik" (12 oy yig'indisi) va
  "Oylik o'rtacha" (yillik ÷ 12) qatorlari qo'shiladi.
- Agregat qatorlardagi `stockout_darajasi_pct` daromad bo'yicha tortilgan: Jami = 15,9%.
  KPI jadvalidagi 8,3% esa kunlar bo'yicha o'rtacha. Ikkalasi ham to'g'ri, faqat har xil
  savolga javob beradi.

### Ikki reja (`new_stockout_rate`, `plan_scenario`, `run_plans`)
- Yangi stock-out = joriy − (zaxira o'zgarishi ÷ 10%) × 4 p.p., 0–100% oralig'ida cheklanadi.
  Cheklangan holatlar `chegaralangan_oylar` ustunida sanaladi, bu loyihada 0 ta.
- Reja oylik ma'lumotga, har bir sinf-oy qatoriga alohida qo'llanadi. Shuning uchun
  "Hozirgi holat" qatori 4-bosqichdagi oylik o'rtacha bilan aynan bir xil chiqadi.
- Yaroqsizlik summasi zaxira bilan bir xil foizda o'zgaradi (daraja saqlanadi).
- `oylik_sof_natija` = hozirgi jami yo'qotish − reja jami yo'qotishi (+ yaxshi).
- `naqd_pul_qoplash_oylari` = bo'shagan naqd pul ÷ oylik qo'shimcha yo'qotish
  (faqat natija salbiy bo'lsa).
- `rejalar_taqqoslash.csv` dagi so'm qiymatlari tarmoq uchun (×8).

### O'z-o'zini tekshirish (`self_check`)
Uch kesim bir xil jamiga yig'iladi · xizmat + stock-out = 100 · tarmoq 42 / 18,6 mlrd ·
ABC kumulyativ ulushi monoton o'sib, 100% bilan tugaydi · yillik = 12 oy yig'indisi ·
KPI va yo'qotishlardagi yaroqsizlik bir xil · `yoqotilgan_yalpi_foyda(100, 0.18)` ·
−20% → +8 p.p., +25% → −10 p.p., chegaradan chiqish holati · "Hozirgi holat" =
yo'qotishlar jadvali · naqd pul 3 720 / 1 950 mln.

## 5. Power BI

Model `powerbi/build_pbip.py` bilan **PBIP** formatida yaratiladi: TMDL'da 12 jadval,
8 bog'lanish, 18 o'lchov; hisobotda 3 ta bo'sh sahifa. Jadval ustunlari va turlari natija
CSV laridan avtomatik olinadi. Uch bosqichda tekshirilgan:
1. TMDL Power BI'ning o'z `TmdlSerializer` kutubxonasida xatosiz o'qildi.
2. Loyiha Power BI Desktop'da (2.155) ochildi va TOM orqali to'liq yangilandi (refresh).
3. DAX o'lchovlari dvigatelda bajarildi va Python natijalariga aynan mos keldi.

Vizuallar avtomatik yaratilmagan (`dashboard_guide.md` bo'yicha qo'shiladi). `.pbix`
kerak bo'lsa, Desktop'da *Save as* orqali olinadi. Tamoyil: DAX faqat oddiy
yig'indi qiladi, murakkab mantiq Python'dan olinadi. 4 ta majburiy o'lchovning
kutilgan qiymatlari pandas'da DAX mantig'ini takrorlab tekshirilgan (`dax_measures.md`,
Nazorat bo'limi).

## 6. Hujjatlar

`make_report_assets.py` grafiklarni (matplotlib) va `reports/build/numbers.json` ni
yaratadi. `build_report.js` (docx) va `build_deck.js` (pptxgenjs) faqat shu JSON'dan
o'qiydi. Natijada hisobot, slaydlar va CSV dagi raqamlar har doim bir xil. Grafik
ranglari rang ko'rligi tekshiruvidan o'tgan juftliklar (daromad/zaxira, yaroqsizlik/stock-out)
va dashboard bilan bir xil.

## 7. Taxminlar va cheklovlar

| Taxmin | Ta'siri |
|---|---|
| Namuna × 8 = tarmoq | Namunadagi dorixonalar tarmoqning o'rtacha dorixonasi deb olingan |
| 30 kunlik oy | Stock-out maxraji va days of cover TZ formulasi bilan bir xil |
| Stock-out qoidasi chiziqli (+25% → −10 p.p., −50% → +20 p.p.) | TZ qoidasi 10% qadam uchun berilgan. Katta o'zgarishlarda haqiqiy bog'liqlik boshqacha bo'lishi mumkin |
| Rejalarda yaroqsizlik darajasi o'zgarmaydi | C bo'yicha ehtiyotkor baho |
| Kapital narxi va savat effekti modelda yo'q | `business_analysis.md` da alohida baholangan (savat effekti uchun ~11× zaxira) |
| Ma'lumot sintetik | Real kompaniyaga tegishli emas |
