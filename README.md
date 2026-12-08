# Shifo Apteka — zaxira bir vaqtda ham ko'p, ham kam

**SQL Server · Python (pandas) · Power BI** · MAAB Academy, Data Analytics Intermediate

120 dorixonalik tarmoqda bir vaqtning o'zida ikki muammo bor: muddati o'tgan tovar har
oy hisobdan chiqariladi, eng ko'p so'raladigan dorilar esa tez-tez tugab qoladi. Moliya
direktori hamma joyda zaxirani 20% ga qisqartirishni taklif qiladi. Bu loyiha
**zaxira aniq qayerda ortiqcha va qayerda yetishmasligini** raqam bilan ko'rsatadi va
ikki rejani solishtiradi.

## Javob

> **Zaxira C sinfda ortiqcha va A sinfda yetishmaydi.** 30 ta kam sotiladigan C SKU
> daromadning 5% ini beradi, lekin zaxiraning 38% ini (7,0 mlrd so'm) egallaydi va oyiga
> 439 mln so'mni yaroqsizlikka yo'qotadi. 12 ta A SKU esa daromadning 78% ini beradi,
> lekin zaxirasi 6 kunga yetadi va har oy 717 mln so'mlik yalpi foyda stock-out tufayli
> hech bir hisobotda ko'rinmasdan yo'qoladi.

| Ko'rsatkich (tarmoq, oylik) | Hozirgi | Moliya rejasi (hamma −20%) | Muqobil reja (A +25%, C −50%) |
|---|---|---|---|
| Bo'shaydigan naqd pul | — | 3 720 mln | 1 950 mln |
| Yaroqsizlik yo'qotishi | 552 mln | 441 mln | 338 mln |
| Stock-out yo'qotishi (ko'rinmaydi) | 806 mln | 1 213 mln | 466 mln |
| **Oylik sof natija** | 0 | **−296 mln** | **+553 mln** |

**Tavsiya:** muqobil reja. U ham naqd pul bo'shatadi, ham oylik yo'qotishni 41% ga
kamaytiradi. Batafsil: [docs/business_analysis.md](docs/business_analysis.md).

![Daromad va zaxira ulushi](reports/figures/abc_daromad_zaxira.png)

## Topshiriladigan materiallar

| # | Texnik topshiriq talabi | Fayl | Holat |
|---|---|---|---|
| 1 | SQL fayli: jadval va to'rtta so'rov | [sql/shifo_apteka.sql](sql/shifo_apteka.sql) | ✅ |
| 2 | Python: generatsiya, KPI, ABC, ikki reja | [generate_data.py](python/generate_data.py), [shifo_apteka_analysis.py](python/shifo_apteka_analysis.py) | ✅ |
| 2a | SQL ichida ikkita CREATE VIEW | `v_sinf_oylik`, `v_sku_yillik` (+ `v_dorixona_yillik`) | ✅ |
| 3 | To'rtta natija fayli (.csv) | [data/results/](data/results) | ✅ |
| 4 | Power BI fayli va PDF eksporti | [Shifo_Apteka.pbix](powerbi/Shifo_Apteka.pbix), [Shifo_Apteka_dashboard.pdf](powerbi/Shifo_Apteka_dashboard.pdf) | ✅ |
| 5 | Tahliliy hujjat (4, 5, 7-vazifalar) | [analytical_report.docx](reports/analytical_report.docx), [business_analysis.md](docs/business_analysis.md) | ✅ |
| 6 | Taqdimot, 5 slayd | [presentation.pptx](reports/presentation.pptx), [presentation.pdf](reports/presentation.pdf) | ✅ |
| 7 | Jonli taqdimot | [taqdimot_5_daqiqa.pdf](reports/taqdimot_5_daqiqa.pdf) — 7 slayd; [taqdimot_5_daqiqa_nutq.pdf](docs/taqdimot_5_daqiqa_nutq.pdf) — 5 daqiqalik nutq; [presentation_script.md](docs/presentation_script.md) — savol-javoblar | 🎤 |
| — | Soft Skills: ma'lumot axloqi keysi | [docs/soft_skills_hr_case.md](docs/soft_skills_hr_case.md) | ✅ |

## Zanjir

```
Python (generatsiya)  →  SQL Server (jadval + view)  →  Python (KPI, ABC, yo'qotish, rejalar)  →  Power BI
  sotuvlar.csv             sotuvlar, v_sinf_oylik,          data/results/*.csv                    3 sahifa
  10 800 qator             v_sku_yillik, v_dorixona_yillik
```

Python tahlili `sotuvlar.csv` ni qayta ochmaydi. U ma'lumotni faqat SQL view'laridan
(`pd.read_sql`) o'qiydi, shuning uchun SQL bosqichi zanjirning haqiqiy qismi.

## Tuzilma

```
Shifo_Apteka/
├── data/
│   ├── raw/sotuvlar.csv                 # Bosqich 0: 15 dorixona × 60 SKU × 12 oy
│   ├── processed/                       # SQL view nusxalari (SQL Server yo'q bo'lsa zaxira manba)
│   └── results/                         # Python natijalari → Power BI
│       ├── kpi_natijalar.csv            # 5 KPI × (umumiy, sinf, dorixona)
│       ├── abc_natijalar.csv            # 60 SKU, kumulyativ ulush, ABC sinfi
│       ├── abc_sinf_xulosa.csv          # sinf bo'yicha: daromad va zaxira ulushi
│       ├── yoqotishlar.csv              # ikki yo'qotish: oylik, yillik, sinf bo'yicha
│       └── rejalar_taqqoslash.csv       # hozirgi / moliya rejasi / muqobil reja
├── sql/shifo_apteka.sql                 # jadval, BULK INSERT, 4 so'rov, 3 view
├── python/
│   ├── generate_data.py                 # Bosqich 0 + 23 ta validatsiya
│   ├── shifo_apteka_analysis.py         # Bosqich 2–5 + o'z-o'zini tekshirish
│   └── make_report_assets.py            # grafiklar + numbers.json
├── powerbi/                             # data model, DAX, dashboard qo'llanmasi, rang mavzusi
├── reports/
│   ├── analytical_report.docx           # tahliliy hisobot (6 sahifa)
│   ├── presentation.pptx / .pdf         # 5 slayd
│   ├── figures/                         # grafiklar
│   └── build/                           # .docx va .pptx yaratuvchi skriptlar (Node.js)
└── docs/
    ├── business_analysis.md             # 7-vazifa: 10 savolga javob, e'tirozlar
    ├── project_documentation.md         # texnik hujjat: qarorlar, taxminlar, tekshiruvlar
    ├── soft_skills_hr_case.md           # Soft Skills: ma'lumot axloqi, HR keysi (a–f)
    └── presentation_script.md           # 10 daqiqalik nutq rejasi va savol-javoblar
```

## Ishga tushirish

Talablar: Python 3.10+, SQL Server 2019+ (Windows auth), ODBC Driver 17/18 for SQL Server.
Hujjatlarni qayta yaratish uchun Node.js 18+ ham kerak.

```powershell
pip install -r requirements.txt
python python/generate_data.py                          # 1) data/raw/sotuvlar.csv
sqlcmd -S localhost -E -C -i sql/shifo_apteka.sql       # 2) BULK INSERT yo'lini avval o'zingiznikiga moslang
python python/shifo_apteka_analysis.py                  # 3) data/results/*.csv
python python/make_report_assets.py                     # 4) grafiklar + numbers.json
cd reports/build; npm install; npm run report; npm run deck   # 5) .docx va .pptx
```

SQL Server bo'lmasa, 3-qadam `data/processed/` dagi view nusxalaridan ishlaydi.

**Power BI:** tayyor dashboard — [Shifo_Apteka.pbix](powerbi/Shifo_Apteka.pbix) va uning
PDF eksporti [Shifo_Apteka_dashboard.pdf](powerbi/Shifo_Apteka_dashboard.pdf) (3 sahifa:
Umumiy manzara, ABC sinflari, Dorixonalar). Xuddi shu hisobot matnli **PBIP** formatida ham
bor: `powerbi/pbip/Shifo_Apteka.pbip` (12 jadval, 8 bog'lanish, 25 DAX o'lchovi; Git'da
o'zgarishlarni ko'rish uchun qulay). Boshqa kompyuterda ochilsa, `ProjectPath` parametrini
o'z papkangizga moslang va **Refresh** bosing. Dashboard raqamlari Python natijalari bilan
bir xil ([dax_measures.md](powerbi/dax_measures.md), Nazorat bo'limi).

## Asosiy taxminlar

- **Namuna va tarmoq.** Topshiriqdagi pul summalari 120 dorixona uchun berilgan.
  Datasetdagi 15 dorixona tarmoqning 1/8 qismiga kalibrlangan, tarmoq summasi =
  namuna × 8. Foizlar masshtabga bog'liq emas.
- **Sinf ulushlari 77,5 / 17,2 / 5,3%.** Aniq 76/18/6 bo'lsa, 80% ABC chegarasi 13-SKU ni
  ham A ga qo'shadi. Ulushlar TZ ruxsat bergan ±3 p.p. ichida tanlangan.
- **Rejalarda** stock-out qoidasi (10% zaxira = 4 p.p.) chiziqli qo'llanadi va
  yaroqsizlik darajasi o'zgarmaydi deb olinadi. Kapital narxi hisobga olinmagan.

To'liq ro'yxat va har bir qaror sababi: [docs/project_documentation.md](docs/project_documentation.md).

## Tekshiruvlar

- `generate_data.py`: 23 ta tekshiruv (qatorlar soni, null, takror qator, ulushlar,
  stock-out va yaroqsizlik darajasi, 3× dorixona farqi, ABC 12/18/30).
- SQL'dagi jadval CSV bilan qatorma-qator solishtirildi: 10 800 qator, 0 farq.
- KPI'lar SQL'da mustaqil qayta hisoblandi, natijalar Python bilan bir xil.
- `shifo_apteka_analysis.py` `self_check()`: uch kesim bir xil jamiga yig'iladi;
  0,55 va 4 p.p. qoidalari; reja naqd pullari (3 720 / 1 950 mln).
- Hisobot va slaydlardagi raqamlar qo'lda yozilmagan, ular `numbers.json` dan olinadi.

> Ma'lumotlar sintetik: texnik topshiriq parametrlari asosida yaratilgan, real
> kompaniyaga tegishli emas.
