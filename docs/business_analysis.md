# "Shifo Apteka" — Yakuniy biznes qarori (7-vazifa)

**Kimga:** Rustam Ochilov, Bosh direktor
**Savol:** "Zaxira qayerda ortiqcha va qayerda yetishmayapti?"
**Manba:** `data/results/*.csv` (Python, SQL view'laridan). Barcha so'm qiymatlari
**tarmoq** uchun (120 dorixona = 15 dorixonalik namuna × 8), **oylik**.

---

## Bir jumlali javob

> **Zaxira C sinfda ortiqcha va A sinfda yetishmaydi.** 30 ta kam sotiladigan C SKU
> daromadning 5% ini beradi, lekin zaxiraning 38% ini (7,0 mlrd so'm) egallaydi va oyiga
> 439 mln so'mni yaroqsizlikka yo'qotadi. 12 ta asosiy A SKU esa daromadning 78% ini
> beradi, lekin zaxirasi atigi 6 kunga yetadi va har oy stock-out tufayli 717 mln so'm
> yalpi foyda hech bir hisobotda ko'rinmasdan yo'qoladi.

---

## 10 savolga javob

### 1. Zaxira qayerda ortiqcha?
**C sinfda.** Unda zaxira 7,0 mlrd so'm (37,6%), daromadga ulushi esa 5,3%.
Zaxira ulushi daromad ulushidan **7,1 barobar** katta. Bu zaxira 94 kunga yetadi va
oyiga 6,3% i yaroqsiz bo'ladi.

### 2. Zaxira qayerda yetishmayapti?
**A sinfda.** Zaxira ulushi 33,3%, daromadga ulushi esa 77,5% (nisbat 0,43). Zaxira
**5,7 kunga** yetadi. Stock-out darajasi 18,2%, ya'ni har bir A mahsulot har dorixonada
oyiga o'rtacha 5,5 kun yo'q bo'ladi. Bekzodning "haftada bir-ikki marta tugaydi"
degan kuzatuvi shu raqam bilan tasdiqlanadi.

### 3. Qaysi sinf eng ko'p daromad keltiradi?
**A**: oyiga 32,6 mlrd so'm, daromadning 77,5% i. Bu 60 SKU ning atigi 12 tasi (20%).

### 4. Qaysi sinf eng ko'p zaxira egallaydi?
**C**: 7,0 mlrd so'm (37,6%). A sinf zaxirasi 6,2 mlrd, B sinfniki 5,4 mlrd.

### 5. Qaysi sinfda yaroqsizlik yo'qotishi yuqori?
**C**: oyiga 439 mln so'm. Bu jami 552 mln yaroqsizlikning **80%** i. Yaroqsizlik
darajasi C da 6,3%, A da 0,4%.

### 6. Qaysi sinfda stock-out yo'qotishi yuqori?
**A**: oyiga 717 mln so'm yo'qotilgan yalpi foyda. Bu jami 806 mln ning **89%** i.

**Ikki yo'qotishni solishtirish:** stock-out (806 mln) yaroqsizlikdan (552 mln) **46%
katta**, lekin moliyaviy hisobotda faqat yaroqsizlik ko'rinadi. Kompaniya ko'rib
turgan narsasini boshqaradi. Shuning uchun moliya direktori kichikroq, ko'rinadigan
yo'qotishga qarab qaror taklif qilyapti va bu kattaroq, ko'rinmas yo'qotishni oshiradi.

### 7. Moliya direktorining rejasi foydalimi?
**Yo'q.** U bir marta **3,72 mlrd** naqd pul beradi, lekin oylik yo'qotishni 1 358 mln
dan **1 654 mln** ga oshiradi (**−296 mln/oy**). Bo'shagan pul **12,6 oyda**
qo'shimcha yo'qotishlarga to'liq ketadi, keyin esa sof zarar boshlanadi. Yillik
hisobda bu −3,6 mlrd so'm.

Lekin reja qisman to'g'ri. Uni sinflarga bo'lib qarasak:

| Sinf | Moliya rejasining oylik ta'siri |
|---|---|
| A (−20%) | **−310 mln**: stock-out 18,2% → 26,2% |
| B (−20%) | −52 mln |
| C (−20%) | **+66 mln**: yaroqsizlik kamayadi |

Kamola C sinf bo'yicha haq. Xato shundaki, bitta qoida (−20%) hamma sinfga bir xil
qo'llanmoqda.

### 8. Muqobil reja yaxshiroqmi?
**Ha.** A +25%, B 0%, C −50%:

| Ko'rsatkich | Hozirgi | Moliya rejasi | Muqobil reja |
|---|---|---|---|
| Zaxira qiymati | 18 600 mln | 14 880 mln | 16 650 mln |
| Bo'shaydigan naqd pul | — | 3 720 mln | **1 950 mln** |
| Oylik yaroqsizlik yo'qotishi | 552 mln | 441 mln | **338 mln** |
| Oylik stock-out yo'qotishi | 806 mln | 1 213 mln | **466 mln** |
| Oylik jami yo'qotish | 1 358 mln | 1 654 mln | **804 mln** |
| **Oylik sof natija** | 0 | **−296 mln** | **+553 mln** |

Muqobil reja ham naqd pul bo'shatadi, ham oylik yo'qotishni 41% ga kamaytiradi.
Daromad manbalari:
- A stock-out 18,2% → 8,2%: **+394 mln**
- C yaroqsizligi yarmiga tushadi: **+220 mln**
- A da qo'shimcha yaroqsizlik: −6 mln
- C da qo'shimcha stock-out: −54 mln

### 9. Qaysi reja tavsiya qilinadi?
**Muqobil reja**, ya'ni sinf bo'yicha zaxira siyosati. Uch gapda asoslash, har birida
bitta raqam:

1. Muqobil reja oylik yo'qotishni **553 mln so'mga** kamaytiradi (yiliga 6,6 mlrd).
   Moliya rejasi esa uni 296 mln ga oshiradi.
2. U ham **1,95 mlrd so'm** naqd pul bo'shatadi. C dan 3,5 mlrd chiqadi, uning
   1,55 mlrd i A ga o'tadi. Demak "muzlatilgan pul" masalasi ham hal bo'ladi.
3. Moliya rejasi bergan qo'shimcha 1,77 mlrd naqd pul farqi muqobil rejaning oylik
   ustunligi hisobiga **2,1 oyda** qoplanadi (oyiga 850 mln farq).

### 10. Bir oy ichida natijani qanday o'lchash mumkin?
Uchta ko'rsatkich, haftalik kuzatiladi:

| # | Ko'rsatkich | Hozir | 1 oydan keyin maqsad | Nega aynan shu |
|---|---|---|---|---|
| 1 | **A sinf stock-out darajasi** | 18,2% | ≤ 10% | A zaxirasi oshirilgani darhol ko'rinadi. Bu ko'rinmas yo'qotishning (717 mln) asosiy manbai |
| 2 | **C sinf days of cover** | 94 kun | ≤ 60 kun (oxirgi maqsad ~47) | C bo'yicha buyurtmalar kamayganini ko'rsatadi. Yaroqsizlik bunga kechikib ergashadi |
| 3 | **Oylik yaroqsizlik hisobdan chiqarish** | 552 mln | pasayish boshlangan (oxirgi maqsad ~340 mln) | Moliya direktori ko'radigan raqam, uning ishonchini saqlaydi |

**Muhim kechikish:** C zaxirasi faqat buyurtmani to'xtatish orqali kamayadi. 94 kunlik
zaxira tabiiy sotuv bilan taxminan 1,5–2 oyda yarmiga tushadi. Shuning uchun birinchi
oyda yaroqsizlik to'liq kamaymaydi. Birinchi oyning asosiy signallari 1 va
2-ko'rsatkichlar.

---

## Bekzodning ehtimoliy e'tirozi

Bekzod A sinfning +25% oshirilishini **qo'llab-quvvatlaydi**, chunki bu aynan uning
shikoyati. A stock-out 5,5 kundan 2,5 kunga tushadi. Lekin C ning 50% ga qisqarishiga
**qarshi chiqadi**:

> *"C dan zaxirani yarmiga kamaytirsangiz, C stock-out 4% dan 24% ga chiqadi. Mijoz kam
> so'raladigan dorini topmasa, faqat o'sha dorini emas, butun savatini boshqa dorixonadan
> oladi. Siz bu yo'qotishni hisoblamagansiz."*

**Raqamlar bilan javob:**
1. TZ qoidasi bo'yicha C dagi qo'shimcha stock-out yo'qotishi oyiga **54 mln so'm**.
   Bunga qarshi C yaroqsizligi **220 mln** kamayadi, A stock-out'i esa **394 mln** ga
   kamayadi.
2. "Savat effekti" haqidagi xavotir asosli, lekin u rejani buzishi uchun C dagi
   stock-out ta'siri hisoblangandan **11 barobar** kuchli bo'lishi kerak. Faqat
   shundagina muqobil rejaning foydasi nolga tushadi.
3. Bekzod qayerda mijoz yo'qotayotgani yaxshi ko'rinadi: hozir mijozlarning asosiy
   qismi **A** dorini topmay ketadi (806 mln ning 717 mln i). Muqobil reja aynan shu
   yo'qotishni 2,2 barobar kamaytiradi.

**Xavfni kamaytirish uchun taklif** (Bekzod bilan kelishib):
- C qisqartirishini ikki bosqichda qilish: −25%, keyin 1 oydan so'ng yana −25%. Har
  bosqichdan keyin C stock-out kuzatiladi.
- C ichida ijtimoiy ahamiyatli, almashtirib bo'lmaydigan dorilar ro'yxatini Bekzod
  tuzadi. Ular qisqartirishdan chiqariladi.
- Avval tarmoqning bir qismida (masalan, bitta shahar) sinab ko'rish, keyin 120
  dorixonaga yoyish.

## Moliya direktori Kamolaning ehtimoliy e'tirozi

> *"Mening rejam 3,72 mlrd beradi, sizniki 1,95 mlrd. 1,77 mlrd kam."*

**Javob:** to'g'ri, lekin moliya rejasi har oy 296 mln yo'qotadi, muqobil reja esa
553 mln tejaydi. Farq oyiga **850 mln**, shuning uchun 1,77 mlrd farq **2,1 oyda**
qoplanadi. Birinchi yil oxiriga kelib muqobil reja moliya rejasidan ~8,4 mlrd so'm
yaxshiroq natija beradi (1,95 + 6,6 = 8,6 mlrd, moliya rejasi esa 3,72 − 3,56 =
0,16 mlrd).

---

## Cheklovlar va taxminlar

| Taxmin | Ta'siri |
|---|---|
| Ma'lumot namunaviy: 15 dorixona, tarmoqqa ×8 ekstrapolyatsiya | Namunadagi dorixonalar tarmoqning o'rtacha dorixonasi deb olingan. Foizlar masshtabga bog'liq emas |
| Stock-out qoidasi (10% zaxira = 4 p.p.) chiziqli qo'llandi: +25% → −10 p.p., −50% → +20 p.p. | TZ qoidasi faqat 10% qadam uchun berilgan. Katta o'zgarishlarda haqiqiy bog'liqlik chiziqli bo'lmasligi mumkin |
| Rejalarda yaroqsizlik darajasi o'zgarmaydi | Kamroq zaxira odatda tezroq aylanadi, ya'ni yaroqsizlik darajasi ham pasayadi. Shuning uchun C bo'yicha baho ehtiyotkor |
| Naqd pulning qiymati (kapital narxi) hisobga olinmagan | TZ da berilmagan. Hisobga olinsa, moliya rejasi biroz yaxshilanadi, lekin oylik 296 mln farqni qoplamaydi |
| "Savat effekti" (mijoz butunlay ketishi) modelda yo'q | Yuqorida e'tiroz sifatida ko'rib chiqildi: reja 11 barobar zaxiraga ega |
