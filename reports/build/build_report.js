// Tahliliy hisobot (.docx) — reports/analytical_report.docx
// Raqamlar reports/build/numbers.json dan (python/make_report_assets.py), qo'lda yozilmaydi.
// Ishga tushirish: node reports/build/build_report.js   (kerak: npm i docx)
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun,
  HeadingLevel, AlignmentType, WidthType, ShadingType, LevelFormat, BorderStyle,
  Footer, PageNumber,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const N = JSON.parse(fs.readFileSync(path.join(__dirname, "numbers.json"), "utf8"));
const FIG = (f) => fs.readFileSync(path.join(ROOT, "reports", "figures", f));

// --- formatlash: o'zbekcha — minglik bo'shliq, o'nlik vergul ---
const num = (v, d = 0) => {
  const [i, f] = Math.abs(v).toFixed(d).split(".");
  const s = i.replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  return (v < 0 ? "−" : "") + s + (f ? "," + f : "");
};
const mln = (v) => num(v) + " mln";
const mlrd = (v) => num(v / 1000, 2) + " mlrd";
const pct = (v, d = 1) => num(v, d) + "%";
const signed = (v) => (v > 0 ? "+" : "") + mln(v);

const FONT = "Arial";
const W = 9026; // A4 kontent kengligi, DXA (1" chekka)
const ACCENT = "1F4E79";

// --- bloklar ---
const P = (text, opts = {}) => new Paragraph({
  spacing: { after: 120, line: 276 }, ...opts,
  children: (Array.isArray(text) ? text : [text]).map((t) =>
    typeof t === "string" ? new TextRun(t) : new TextRun(t)),
});
const B = (text) => ({ text, bold: true });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const LI = (text, ref = "bullets") => new Paragraph({
  numbering: { reference: ref, level: 0 }, spacing: { after: 60, line: 276 },
  children: (Array.isArray(text) ? text : [text]).map((t) => new TextRun(t)),
});
const IMG = (file, h) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { before: 120, after: 200 },
  children: [new ImageRun({ type: "png", data: FIG(file),
    transformation: { width: 600, height: h },
    altText: { title: file, description: file, name: file } })],
});
const CAPTION = (t) => new Paragraph({
  spacing: { after: 200 }, children: [new TextRun({ text: t, italics: true, size: 18, color: "52514E" })],
});

const border = { style: BorderStyle.SINGLE, size: 4, color: "C9CED6" };
const borders = { top: border, bottom: border, left: border, right: border };
function TABLE(headers, rows, widths, boldLast = false) {
  const total = widths.reduce((a, b) => a + b, 0);
  const w = widths.map((x) => Math.round((x / total) * W));
  w[w.length - 1] += W - w.reduce((a, b) => a + b, 0);
  const cell = (text, i, header, bold) => new TableCell({
    width: { size: w[i], type: WidthType.DXA }, borders,
    shading: header ? { fill: ACCENT, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({
      // raqamlar o'ngga, matn chapga
      alignment: i > 0 && /^[−+\-≤\d—]/.test(String(text)) ? AlignmentType.RIGHT : AlignmentType.LEFT,
      children: [new TextRun({ text: String(text), bold: header || bold, size: 19,
                               color: header ? "FFFFFF" : "1F2A30" })] })],
  });
  return new Table({
    width: { size: W, type: WidthType.DXA }, columnWidths: w,
    rows: [
      new TableRow({ tableHeader: true, children: headers.map((h, i) => cell(h, i, true)) }),
      ...rows.map((r, ri) => new TableRow({
        children: r.map((c, i) => cell(c, i, false, boldLast && ri === rows.length - 1)) })),
    ],
  });
}
const GAP = () => new Paragraph({ spacing: { after: 120 }, children: [] });

// --- raqamlar ---
const S = N.sinf, L = N.yoqotish, R = N.reja, X = N.xulosa, U = N.umumiy;
const now = R["Hozirgi holat"].Jami, fin = R["Moliya rejasi"].Jami, alt = R["Muqobil reja"].Jami;

const answer =
  `Zaxira C sinfda ortiqcha va A sinfda yetishmaydi. ${S.C.sku} ta kam sotiladigan C SKU daromadning ` +
  `${pct(S.C.daromad_ulushi, 0)} ini beradi, lekin zaxiraning ${pct(S.C.zaxira_ulushi, 0)} ini ` +
  `(${mlrd(S.C.zaxira)} so'm) egallaydi va oyiga ${mln(L.C.yaroqsizlik)} so'mni yaroqsizlikka yo'qotadi. ` +
  `${S.A.sku} ta asosiy A SKU esa daromadning ${pct(S.A.daromad_ulushi, 0)} ini beradi, lekin ` +
  `zaxirasi ${num(S.A.days_of_cover, 0)} kunga yetadi va har oy ${mln(L.A.stockout)} so'mlik yalpi ` +
  `foyda stock-out tufayli hech bir hisobotda ko'rinmasdan yo'qoladi.`;

const children = [
  // Sarlavha
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "MAAB Academy · Data Analytics Intermediate", size: 20, color: "52514E" })] }),
  new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun("\"Shifo Apteka\": zaxira bir vaqtda ham ko'p, ham kam")] }),
  P([{ text: "Tahliliy hisobot · Tijorat bo'limi, ma'lumotlar tahlilchisi · Bosh direktor Rustam Ochilov uchun", color: "52514E" }]),
  P([{ text: `Barcha so'm qiymatlari 120 dorixonalik tarmoq uchun, oylik (15 dorixonalik namuna × 8), agar boshqacha ko'rsatilmagan bo'lsa.`, italics: true, color: "52514E", size: 19 }]),

  H1("1. Qisqa xulosa"),
  P([B("Bosh direktorning savoli: "), "\"Zaxira qayerda ortiqcha va qayerda yetishmayapti?\""]),
  P([B("Javob: "), answer]),
  P([B("Tavsiya: "), `moliya direktorining "hamma joyda −20%" rejasi o'rniga sinf bo'yicha siyosatni qo'llash: A +25%, B o'zgarmaydi, C −50%. ` +
     `Bu reja oylik yo'qotishni ${mln(now.jami_yoqotish)} dan ${mln(alt.jami_yoqotish)} so'mga tushiradi (${signed(alt.sof_natija)}/oy) ` +
     `va baribir ${mlrd(alt.naqd_pul)} so'm naqd pul bo'shatadi. Moliya rejasi esa oylik natijani ${mln(Math.abs(fin.sof_natija))} so'mga yomonlashtiradi.`]),

  H1("2. Biznes muammo"),
  P(`"Shifo Apteka" Toshkent, Samarqand, Farg'ona va Buxorodagi 120 ta dorixonadan iborat tarmoq. Kompaniyada bir vaqtning o'zida ikki zid muammo bor:`),
  LI("Buxgalteriya har oy yaroqlilik muddati o'tgan tovarni hisobdan chiqaradi. Demak tarmoqda ortiqcha tovar bor."),
  LI("Dorixona mudirlari eng ko'p so'raladigan dorilar haftada bir-ikki marta tugab qolishidan shikoyat qiladi. Demak tovar yetishmaydi."),
  P(`Moliya direktori Kamola Umarova omborda turgan ${mlrd(U.zaxira)} so'mlik "muzlatilgan pul"ni ko'rib, barcha dorixonalarda zaxirani 20% ga qisqartirishni taklif qiladi. ` +
    `Dorixonalar bo'limi boshlig'i Bekzod Salimov bunga qarshi, lekin uning qo'lida raqam yo'q. Bosh direktorga uchinchi javob kerak: zaxira aniq qayerda ortiqcha va qayerda yetishmaydi.`),
  P(`Muammoning asosi: ikki yo'qotishdan biri (yaroqsizlik) moliyaviy hisobotda ko'rinadi, ikkinchisi (stock-out tufayli sotilmagan tovar) umuman ko'rinmaydi. Kompaniya esa ko'rib turgan narsasini boshqaradi.`),

  H1("3. Ma'lumotlar"),
  P(`Tahlil 15 dorixona × 60 SKU × 12 oy (2025) = 10 800 qatorli namunaviy dataset asosida qilindi. Ustunlar: dorixona_id, sku_id, sinf, oy, daromad, zaxira_qiymati, stockout_kunlari, yaroqsizlik_summasi. ` +
    `Ma'lumot Python'da texnik topshiriqdagi parametrlar bo'yicha yaratildi (seed = 42, qayta yaratilsa natija aynan bir xil chiqadi).`),
  TABLE(["Parametr", "Texnik topshiriq", "Datasetda"], [
    ["Oylik daromad, tarmoq", "42 000 mln", mln(U.oylik_daromad)],
    ["Zaxira, tarmoq", "18 600 mln", mln(U.zaxira)],
    ["A / B / C daromad ulushi", "76% / 18% / 6% (±3 p.p.)", `${pct(S.A.daromad_ulushi)} / ${pct(S.B.daromad_ulushi)} / ${pct(S.C.daromad_ulushi)}`],
    ["A / B / C stock-out", "18% / 9% / 4%", `${pct(S.A.stockout_pct)} / ${pct(S.B.stockout_pct)} / ${pct(S.C.stockout_pct)}`],
    ["A / B / C yaroqsizlik", "0,4% / 1,6% / 6,2%", `${pct(S.A.yaroqsizlik_pct, 2)} / ${pct(S.B.yaroqsizlik_pct, 2)} / ${pct(S.C.yaroqsizlik_pct, 2)}`],
    ["Eng katta / eng kichik dorixona", "3 barobar", `${num(U.dorixona_max_min, 2)} barobar`],
  ], [34, 33, 33]),
  GAP(),
  P([B("15 va 120 dorixona farqi. "), `Topshiriqdagi pul qiymatlari 120 dorixonalik tarmoq uchun berilgan, datasetda esa 15 ta dorixona bor. Shuning uchun namunadagi so'm summalari tarmoqning 1/8 qismiga kalibrlandi: oyiga 5 250 mln daromad, 2 325 mln zaxira. ` +
     `Tarmoq summasi namuna summasini 8 ga ko'paytirib olinadi. Foizli ko'rsatkichlar masshtabga bog'liq emas. Taxmin: namunadagi dorixonalar tarmoqning o'rtacha dorixonasi.`]),
  P([B("Sinf ulushlari 76/18/6 emas, 77,5/17,2/5,3. "), `Aniq 76% bo'lganda, 80% chegarasi 13-SKU ni ham A ga qo'shib yuboradi va 12/18/30 taqsimoti buziladi. Shuning uchun ulushlar topshiriq ruxsat bergan ±3 p.p. ichida tanlandi. Natijada ABC tahlili 60 SKU ning hammasini 1-jadvaldagi sinfiga to'g'ri ajratdi.`]),

  H1("4. Metodologiya"),
  P("Tahlil uch vositadan iborat bitta zanjir. Har bir bosqich oldingisining natijasidan boshlanadi:"),
  TABLE(["Bosqich", "Vosita", "Kiradi", "Chiqadi"], [
    ["0. Ma'lumot", "Python", "TZ parametrlari", "sotuvlar.csv (10 800 qator)"],
    ["1. Saqlash", "SQL Server", "sotuvlar.csv", "sotuvlar jadvali, 3 view"],
    ["2–5. Tahlil", "Python (pandas)", "SQL view'lari (pd.read_sql)", "4 natija CSV"],
    ["6. Ko'rsatish", "Power BI", "SQL jadval + natija CSV", "3 sahifali dashboard"],
    ["7. Qaror", "—", "Dashboard + natijalar", "Hisobot, slaydlar"],
  ], [18, 18, 32, 32]),
  GAP(),
  P(`Python sotuvlar.csv ni qayta ochmaydi, ma'lumotni faqat SQL view'laridan o'qiydi: v_sinf_oylik, v_sku_yillik va v_dorixona_yillik. Uchinchi view'ni o'zim qo'shdim, chunki KPI dorixona kesimida ham so'ralgan. Python natijalari SQL'da mustaqil qayta hisoblanib tekshirildi.`),
  H2("Formulalar (texnik topshiriqdan)"),
  LI("Stock-out darajasi = stock-out kunlari ÷ jami kunlar × 100 (jami kunlar = qatorlar soni × 30)"),
  LI("Xizmat darajasi = 100 − stock-out darajasi"),
  LI("Yaroqsizlik yo'qotishi = zaxira qiymati × yaroqsizlik darajasi"),
  LI("Zaxira aylanmasi = yillik daromad ÷ o'rtacha zaxira"),
  LI("Days of cover = zaxira qiymati ÷ (oylik daromad ÷ 30)"),
  LI("Yo'qotilgan sotuv = sinf daromadi × stock-out darajasi (ulush) × 0,55; yo'qotilgan yalpi foyda = yo'qotilgan sotuv × 22%"),
  LI("Rejalar: zaxira 10% kamaysa stock-out +4 p.p., oshsa −4 p.p. (chiziqli, 0–100% oralig'ida cheklangan)"),
  LI("ABC: SKU lar yillik daromad bo'yicha kamayish tartibida; kumulyativ ulush ≤ 80% → A, ≤ 95% → B, qolgani → C"),

  H1("5. KPI natijalari"),
  TABLE(["Kesim", "Stock-out", "Xizmat darajasi", "Yaroqsizlik", "Aylanma, marta/yil", "Days of cover, kun"], [
    ["Umumiy", pct(U.stockout_pct), pct(100 - U.stockout_pct), pct(L.Jami.yaroqsizlik / U.zaxira * 100, 2), num(U.aylanma, 1), num(U.days_of_cover, 1)],
    ...["A", "B", "C"].map((s) => [`${s} sinf`, pct(S[s].stockout_pct), pct(100 - S[s].stockout_pct), pct(S[s].yaroqsizlik_pct, 2), num(S[s].aylanma, 1), num(S[s].days_of_cover, 1)]),
  ], [16, 14, 16, 14, 20, 20]),
  GAP(),
  P(`Tarmoq bo'yicha o'rtacha ko'rsatkich (${num(U.days_of_cover, 1)} kunlik zaxira, ${pct(U.stockout_pct)} stock-out) muammoni yashiradi. A sinf zaxirasi ${num(S.A.days_of_cover, 1)} kunga yetadi va har bir A mahsulot har dorixonada oyiga o'rtacha ${num(S.A.stockout_pct * 0.3, 1)} kun yo'q bo'ladi. C sinf zaxirasi esa ${num(S.C.days_of_cover, 0)} kunga, ya'ni 3 oydan ko'proqqa yetadi. ` +
    `Dorixonalar kesimida days of cover deyarli bir xil (${num(U.dorixona_doc_min, 1)}–${num(U.dorixona_doc_max, 1)} kun). Demak muammo alohida dorixonalarda emas, mahsulot sinfida.`),

  H1("6. ABC tahlili"),
  TABLE(["Sinf", "SKU soni", "SKU ulushi", "Daromad ulushi", "Zaxira ulushi", "Zaxira ÷ daromad", "Stock-out", "Yaroqsizlik"],
    ["A", "B", "C"].map((s) => [s, S[s].sku, pct(S[s].sku / 60 * 100, 0), pct(S[s].daromad_ulushi), pct(S[s].zaxira_ulushi), num(S[s].nisbat, 2), pct(S[s].stockout_pct), pct(S[s].yaroqsizlik_pct, 2)]),
    [8, 11, 11, 14, 14, 15, 13, 14]),
  IMG("abc_daromad_zaxira.png", 274),
  P([B("Burilish nuqtasi (e band). "), `Zaxira ulushi daromad ulushiga teskari taqsimlangan. C sinf daromadning ${pct(S.C.daromad_ulushi)} ini beradi, lekin zaxiraning eng katta qismini (${pct(S.C.zaxira_ulushi)}) egallaydi: zaxira daromadga nisbatan ${num(S.C.nisbat, 1)} barobar ko'p. ` +
     `A sinf daromadning ${pct(S.A.daromad_ulushi)} ini beradi, lekin zaxiraning faqat ${pct(S.A.zaxira_ulushi)} ini oladi (nisbat ${num(S.A.nisbat, 2)}). Kompaniya hamma sinfga bir xil zaxira siyosatini qo'llamoqda. Natijada pul sekin sotiladigan tovarda muzlaydi, tez sotiladigan tovar esa tugab qoladi.`]),

  H1("7. Ikki yo'qotish"),
  TABLE(["Sinf", "Yaroqsizlik, oylik", "Stock-out: yo'qotilgan yalpi foyda, oylik", "Jami, oylik", "Kattarog'i"],
    [...["A", "B", "C"].map((s) => [`${s} sinf`, mln(L[s].yaroqsizlik), mln(L[s].stockout), mln(L[s].jami), L[s].stockout > L[s].yaroqsizlik ? "Stock-out" : "Yaroqsizlik"]),
     ["Jami", mln(L.Jami.yaroqsizlik), mln(L.Jami.stockout), mln(L.Jami.jami), "Stock-out"]],
    [14, 20, 30, 18, 18], true),
  IMG("ikki_yoqotish.png", 274),
  P(`Yillik hisobda yaroqsizlikdan ${mlrd(L.Jami.yillik_yaroqsizlik)}, stock-out'dan ${mlrd(L.Jami.yillik_stockout)} so'm yo'qotiladi. ` +
    `Stock-out yo'qotishi yaroqsizlikdan ${pct(X.stockout_vs_yaroq_pct, 0)} katta va uning ${pct(L.A.stockout / L.Jami.stockout * 100, 0)} i A sinfda to'plangan. Yaroqsizlikning ${pct(L.C.yaroqsizlik / L.Jami.yaroqsizlik * 100, 0)} i esa C sinfdan keladi.`),
  IMG("yoqotish_oylik.png", 240),
  P([B("Qaysi yo'qotish ko'rinadi (d band)? "), `Yaroqsizlik buxgalteriyada "hisobdan chiqarish" sifatida har oy qayd etiladi. Stock-out tufayli sotilmagan tovar hech qayerda yozilmaydi: mijoz dorini topmay boshqa dorixonaga ketadi. ` +
     `Shuning uchun moliya direktori kichikroq, ko'rinadigan yo'qotishni (${mln(L.Jami.yaroqsizlik)}) kamaytirishni taklif qilmoqda. Bu esa kattaroq, ko'rinmas yo'qotishni (${mln(L.Jami.stockout)}) yanada oshiradi.`]),

  H1("8. Ikki rejani taqqoslash"),
  TABLE(["Ko'rsatkich (tarmoq, oylik)", "Hozirgi", "Moliya rejasi (hamma −20%)", "Muqobil reja (A +25%, C −50%)"], [
    ["Zaxira qiymati", mln(now.zaxira), mln(fin.zaxira), mln(alt.zaxira)],
    ["Bo'shaydigan naqd pul (bir martalik)", "—", mln(fin.naqd_pul), mln(alt.naqd_pul)],
    ["A / B / C stock-out", ["A", "B", "C"].map((s) => pct(R["Hozirgi holat"][s].stockout_pct)).join(" / "), ["A", "B", "C"].map((s) => pct(R["Moliya rejasi"][s].stockout_pct)).join(" / "), ["A", "B", "C"].map((s) => pct(R["Muqobil reja"][s].stockout_pct)).join(" / ")],
    ["Oylik yaroqsizlik yo'qotishi", mln(now.yaroqsizlik), mln(fin.yaroqsizlik), mln(alt.yaroqsizlik)],
    ["Oylik stock-out yo'qotishi", mln(now.stockout), mln(fin.stockout), mln(alt.stockout)],
    ["Oylik jami yo'qotish", mln(now.jami_yoqotish), mln(fin.jami_yoqotish), mln(alt.jami_yoqotish)],
    ["Oylik sof natija (hozirgiga nisbatan)", "0", signed(fin.sof_natija), signed(alt.sof_natija)],
  ], [34, 18, 24, 24], true),
  IMG("ikki_reja.png", 240),
  P([B("Almashuv foydalimi (d band)? "), `Moliya rejasi bir martada ${mln(fin.naqd_pul)} naqd pul beradi, lekin har oy ${mln(Math.abs(fin.sof_natija))} so'm qo'shimcha yo'qotish keltiradi. Bu naqd pul ${num(X.moliya_qoplash_oy, 1)} oyda qo'shimcha yo'qotishlarga to'liq ketadi, yillik natija ${mln(X.moliya_yillik)}. Shuning uchun bu almashuv foydali emas.`]),
  P(`Sinflarga bo'lib qaraganda, moliya rejasi C sinfda foydali (${signed(R["Moliya rejasi"].C.sof_natija)}/oy), lekin A sinfda zararli (${signed(R["Moliya rejasi"].A.sof_natija)}/oy). Xato hamma sinfga bitta qoidani qo'llashda. ` +
    `Muqobil reja ham ${mln(alt.naqd_pul)} naqd pul bo'shatadi, ham oyiga ${mln(alt.sof_natija)} tejaydi. Asosiy manba: A stock-out ${pct(R["Hozirgi holat"].A.stockout_pct)} dan ${pct(R["Muqobil reja"].A.stockout_pct)} ga tushadi.`),

  H1("9. Tavsiya"),
  P([B("Qaror: "), "muqobil rejani, ya'ni ABC sinfi bo'yicha zaxira siyosatini qabul qilish."]),
  LI(`Oylik yo'qotish ${mln(alt.sof_natija)} so'mga kamayadi (yiliga ${mlrd(X.muqobil_yillik)}). Moliya rejasi esa uni ${mln(Math.abs(fin.sof_natija))} ga oshiradi.`, "numbers"),
  LI(`Reja ham ${mlrd(alt.naqd_pul)} so'm naqd pul bo'shatadi: C dan ${mlrd(R["Muqobil reja"].C.naqd_pul)} chiqadi, ${mlrd(-R["Muqobil reja"].A.naqd_pul)} i A ga o'tadi.`, "numbers"),
  LI(`Moliya rejasi bergan qo'shimcha ${mln(X.naqd_farq)} naqd pul farqi muqobil rejaning oylik ustunligi (${mln(X.oylik_farq)}/oy) hisobiga ${num(X.farq_qoplash_oy, 1)} oyda qoplanadi.`, "numbers"),
  H2("Bir oyda kuzatiladigan uchta ko'rsatkich"),
  TABLE(["Ko'rsatkich", "Hozir", "1 oydan keyin maqsad", "Nega"], [
    ["A sinf stock-out darajasi", pct(S.A.stockout_pct), "≤ 10%", "Ko'rinmas yo'qotishning asosiy manbai; A zaxirasi oshirilgani darhol ko'rinadi"],
    ["C sinf days of cover", `${num(S.C.days_of_cover, 0)} kun`, "≤ 60 kun", "C buyurtmalari to'xtatilganini ko'rsatadi"],
    ["Oylik yaroqsizlik hisobdan chiqarish", mln(L.Jami.yaroqsizlik), "pasayish boshlangan", "Moliya direktori ko'radigan raqam"],
  ], [28, 14, 18, 40]),
  GAP(),
  P(`C zaxirasi faqat buyurtmani to'xtatish orqali kamayadi: ${num(S.C.days_of_cover, 0)} kunlik zaxira tabiiy sotuv bilan taxminan 1,5–2 oyda yarmiga tushadi. Shuning uchun birinchi oyda yaroqsizlik to'liq kamaymaydi. Birinchi oyning asosiy signallari 1 va 2-ko'rsatkichlar.`),
  H2("Bekzodning e'tirozi va javob"),
  P([B("E'tiroz: "), `"C dan zaxirani yarmiga kamaytirsangiz, C stock-out ${pct(S.C.stockout_pct, 0)} dan ${pct(R["Muqobil reja"].C.stockout_pct, 0)} ga chiqadi. Mijoz kam so'raladigan dorini topmasa, butun savatini boshqa dorixonadan oladi."`]),
  P([B("Javob: "), `TZ qoidasi bo'yicha C dagi qo'shimcha stock-out yo'qotishi oyiga ${mln(R["Muqobil reja"].C.stockout - R["Hozirgi holat"].C.stockout)}. ` +
     `Bunga qarshi C yaroqsizligi ${mln(R["Hozirgi holat"].C.yaroqsizlik - R["Muqobil reja"].C.yaroqsizlik)}, A stock-out yo'qotishi esa ${mln(R["Hozirgi holat"].A.stockout - R["Muqobil reja"].A.stockout)} kamayadi. ` +
     `Reja zararga o'tishi uchun C dagi ta'sir hisoblangandan taxminan 11 barobar kuchli bo'lishi kerak. Xavfni kamaytirish uchun: C ni ikki bosqichda qisqartirish (−25% + −25%), almashtirib bo'lmaydigan C dorilarini himoya ro'yxatiga olish va avval bitta shaharda sinab ko'rish.`]),
  P([B("Kamolaning e'tirozi: "), `"Muqobil reja ${mln(X.naqd_farq)} kam naqd pul beradi." `, B("Javob: "), `oylik farq ${mln(X.oylik_farq)}, shuning uchun bu farq ${num(X.farq_qoplash_oy, 1)} oyda qoplanadi.`]),

  H1("10. Yakuniy xulosa"),
  P(`"Zaxira ko'p" va "zaxira kam" degan ikki javob ham bir vaqtda to'g'ri, faqat ular har xil sinflar haqida. Ortiqcha zaxira C sinfda: ${mlrd(S.C.zaxira)} so'm, ${num(S.C.days_of_cover, 0)} kunlik. Yetishmovchilik A sinfda: ${num(S.A.days_of_cover, 1)} kunlik zaxira, ${pct(S.A.stockout_pct)} stock-out. ` +
    `Bitta umumiy qisqartirish ko'rinadigan yo'qotishni kamaytiradi, lekin ko'rinmas va kattaroq yo'qotishni oshiradi. Sinf bo'yicha qayta taqsimlash esa ikkalasini ham kamaytiradi va naqd pul ham bo'shatadi.`),
  H2("Cheklovlar"),
  LI("Ma'lumot namunaviy: 15 dorixona, tarmoqqa ×8 ekstrapolyatsiya qilingan."),
  LI("Stock-out qoidasi katta o'zgarishlarga (+25%, −50%) chiziqli qo'llandi."),
  LI("Rejalarda yaroqsizlik darajasi o'zgarmaydi deb olindi; C bo'yicha bu ehtiyotkor baho."),
  LI("Naqd pulning qiymati (kapital narxi) va savat effekti modelda yo'q; ularning ta'siri 9-bo'limda baholangan."),
];

const doc = new Document({
  creator: "Shifo Apteka tahlil loyihasi",
  title: "Shifo Apteka — tahliliy hisobot",
  styles: {
    default: { document: { run: { font: FONT, size: 21 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", next: "Normal",
        run: { font: FONT, size: 40, bold: true, color: ACCENT },
        paragraph: { spacing: { before: 0, after: 160 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: ACCENT },
        paragraph: { spacing: { before: 320, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: "1F2A30" },
        paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
  ] },
  sections: [{
    properties: { page: { margin: { top: 1300, bottom: 1300, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
      children: [new TextRun({ text: "Shifo Apteka · tahliliy hisobot · ", size: 16, color: "8A8F98" }),
                 new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "8A8F98" })] })] }) },
    children,
  }],
});

const out = path.join(ROOT, "reports", "analytical_report.docx");
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(out, buf); console.log("Saqlandi:", out); });
