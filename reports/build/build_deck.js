// 5 slaydli taqdimot — reports/presentation.pptx
// Raqamlar reports/build/numbers.json dan. Ishga tushirish: node reports/build/build_deck.js
// Kerak: npm i pptxgenjs; APPLY_THEME muhit o'zgaruvchisi — pptx skill'ning apply_theme.js yo'li (ixtiyoriy).
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const N = JSON.parse(fs.readFileSync(path.join(__dirname, "numbers.json"), "utf8"));
const OUT = path.join(ROOT, "reports", "presentation.pptx");

const num = (v, d = 0) => {
  const [i, f] = Math.abs(v).toFixed(d).split(".");
  return (v < 0 ? "−" : "") + i.replace(/\B(?=(\d{3})+(?!\d))/g, " ") + (f ? "," + f : "");
};
const pct = (v, d = 0) => num(v, d) + "%";

const THEME = {
  name: "Shifo Apteka",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F2A30", lt1: "FFFFFF", dk2: "12343B", lt2: "EEF3F3",
    accent1: "2A78D6", accent2: "1BAF7A", accent3: "EB6834",
    accent4: "6250D6", accent5: "0CA30C", accent6: "D03B3B",
    hlink: "2A78D6", folHlink: "6250D6",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Shifo Apteka — zaxira bir vaqtda ham ko'p, ham kam";
const C = pres.SchemeColor;

// --- Layoutlar ---
pres.defineSlideMaster({
  title: "DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.45, w: 8.8, h: 1.1,
      fontSize: 32, bold: true, color: C.background1, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.5, 0.5, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75,
      fontSize: 30, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Shifo Apteka · tarmoq (120 dorixona), oylik, mln so'm",
      options: { x: 0.5, y: 5.2, w: 6.5, h: 0.3, fontSize: 10, color: "6B7780", margin: 0 } } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontSize: 10, color: "6B7780", align: "right" },
});

const S = N.sinf, L = N.yoqotish, R = N.reja, X = N.xulosa;
const now = R["Hozirgi holat"].Jami, fin = R["Moliya rejasi"].Jami, alt = R["Muqobil reja"].Jami;

const txt = (slide, text, o) => slide.addText(text, { isTextBox: true, margin: 0, ...o });
const card = (slide, x, y, w, h, fill, name) => slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
  x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill }, objectName: name });
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  catAxisLabelColor: "52514E", valAxisLabelColor: "52514E", dataLabelColor: "1F2A30",
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 10, dataLabelFontSize: 11, legendFontSize: 11 };

// ---------- 1. Savol va javob ----------
pres.addSection({ title: "Savol" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Savol" });
txt(s, "BOSH DIREKTORNING SAVOLI", { x: 0.6, y: 0.25, w: 8.8, h: 0.25, fontSize: 11, bold: true,
  color: C.accent2, charSpacing: 2, objectName: "kicker" });
s.addText("\"Zaxira qayerda ortiqcha va qayerda yetishmayapti?\"", { placeholder: "title", italic: true });
txt(s, "Javob: ikkalasi ham bir vaqtda to'g'ri, faqat har xil sinflarda", {
  x: 0.6, y: 1.55, w: 8.8, h: 0.4, fontSize: 16, color: C.background2, objectName: "answer-lead" });

const tile1 = (x, head, big, bigLabel, small, color, name) => {
  card(s, x, 2.15, 4.2, 2.55, "1B4A53", name + "-bg");
  txt(s, head, { x: x + 0.3, y: 2.3, w: 3.6, h: 0.4, fontSize: 16, bold: true, color, objectName: name + "-head" });
  txt(s, big, { x: x + 0.3, y: 2.75, w: 3.6, h: 0.9, fontSize: 48, bold: true, color: C.background1,
    fontFace: THEME.headFontFace, objectName: name + "-big" });
  txt(s, bigLabel, { x: x + 0.3, y: 3.6, w: 3.6, h: 0.35, fontSize: 14, color: C.background2, objectName: name + "-label" });
  txt(s, small, { x: x + 0.3, y: 3.95, w: 3.6, h: 0.6, fontSize: 14, color: C.background1, objectName: name + "-small" });
};
tile1(0.6, "C sinf: zaxira ORTIQCHA", `${pct(S.C.zaxira_ulushi)}`, "zaxiraning ulushi",
  `daromadning atigi ${pct(S.C.daromad_ulushi)} i · ${num(S.C.days_of_cover)} kunlik zaxira`, "F5A37A", "tileC");
tile1(5.2, "A sinf: zaxira YETISHMAYDI", `${pct(S.A.daromad_ulushi)}`, "daromadning ulushi",
  `zaxira ${num(S.A.days_of_cover, 1)} kunga yetadi · stock-out ${pct(S.A.stockout_pct, 1)}`, "8FD9B8", "tileA");
txt(s, "15 dorixonalik namuna (10 800 qator, 2025), tarmoqqa ×8 · SQL Server → Python → Power BI", {
  x: 0.6, y: 4.95, w: 8.8, h: 0.3, fontSize: 10, color: "A9C2C6", objectName: "source" });
s.addNotes(
  `Rustam Ochilov so'radi: zaxira qayerda ortiqcha va qayerda yetishmayapti. Bir jumlali javobim: ` +
  `zaxira C sinfda ortiqcha — ${S.C.sku} ta kam sotiladigan SKU daromadning ${pct(S.C.daromad_ulushi)} ini beradi, ` +
  `lekin zaxiraning ${pct(S.C.zaxira_ulushi)} ini egallaydi; A sinfda esa yetishmaydi — ${S.A.sku} ta SKU daromadning ` +
  `${pct(S.A.daromad_ulushi)} ini beradi, lekin zaxirasi ${num(S.A.days_of_cover, 1)} kunga yetadi. Shuning uchun Kamola ham, Bekzod ham haq — ` +
  `faqat har xil sinflar haqida gapirmoqda.`);

// ---------- 2. Zaxira qayerda yotibdi ----------
pres.addSection({ title: "Tahlil" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Tahlil" });
s.addText("Zaxira daromadga teskari yotibdi", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Daromad ulushi", labels: ["A sinf (12 SKU)", "B sinf (18 SKU)", "C sinf (30 SKU)"],
    values: ["A", "B", "C"].map((k) => S[k].daromad_ulushi / 100) },
  { name: "Zaxira ulushi", labels: ["A sinf (12 SKU)", "B sinf (18 SKU)", "C sinf (30 SKU)"],
    values: ["A", "B", "C"].map((k) => S[k].zaxira_ulushi / 100) },
], { x: 0.5, y: 1.2, w: 5.6, h: 3.85, barDir: "bar", barGrouping: "clustered", barGapWidthPct: 60,
  chartColors: [HEX.accent1, HEX.accent2], showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: "0%", valAxisHidden: true, valGridLine: { style: "none" },
  catGridLine: { style: "none" }, catAxisOrientation: "maxMin", valAxisMaxVal: 0.95,
  showLegend: true, legendPos: "b", ...chartText, objectName: "abc-chart",
  altText: "Daromad va zaxira ulushi: A 78% va 33%, B 17% va 29%, C 5% va 38%" });

const callout = (y, head, big, body, color, name) => {
  card(s, 6.4, y, 3.1, 1.8, "F2F5F7", name + "-bg");
  txt(s, head, { x: 6.6, y: y + 0.12, w: 2.8, h: 0.3, fontSize: 13, bold: true, color, objectName: name + "-head" });
  txt(s, big, { x: 6.6, y: y + 0.45, w: 2.8, h: 0.6, fontSize: 32, bold: true, color: C.text2,
    fontFace: THEME.headFontFace, objectName: name + "-big" });
  txt(s, body, { x: 6.6, y: y + 1.05, w: 2.8, h: 0.65, fontSize: 12, color: C.text1, objectName: name + "-body" });
};
callout(1.2, "C sinf: ortiqcha", `${num(S.C.nisbat, 1)}×`,
  `zaxira daromadga nisbatan; ${num(S.C.days_of_cover)} kunlik, ${pct(S.C.yaroqsizlik_pct, 1)} i oyiga yaroqsiz bo'ladi`, HEX.accent3, "callC");
callout(3.2, "A sinf: yetishmaydi", `${num(S.A.days_of_cover, 1)} kun`,
  `zaxira shuncha kunga yetadi; har A mahsulot oyiga ${num(S.A.stockout_pct * 0.3, 1)} kun yo'q`, HEX.accent4, "callA");
s.addNotes(
  `ABC tahlili: SKU lar yillik daromad bo'yicha tartiblandi, 80/95% chegaralari 12/18/30 ni berdi — texnik topshiriqdagi jadval bilan to'liq mos. ` +
  `Asosiy topilma: C sinf daromadning ${pct(S.C.daromad_ulushi, 1)} ini beradi, zaxiraning ${pct(S.C.zaxira_ulushi, 1)} ini egallaydi. ` +
  `A sinf esa daromadning ${pct(S.A.daromad_ulushi, 1)} ini beradi, zaxiraning ${pct(S.A.zaxira_ulushi, 1)} ini oladi. ` +
  `Muammo dorixonalarda emas: 15 dorixonaning hammasida days of cover ${num(N.umumiy.dorixona_doc_min, 1)}–${num(N.umumiy.dorixona_doc_max, 1)} kun. Muammo sinfda.`);

// ---------- 3. Ikki yo'qotish ----------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Tahlil" });
s.addText(`Ko'rinmas yo'qotish ${pct(X.stockout_vs_yaroq_pct)} katta`, { placeholder: "title" });
const lossTile = (y, color, big, head, body, name) => {
  card(s, 0.5, y, 3.6, 1.8, "F2F5F7", name + "-bg");
  s.addShape(pres.shapes.OVAL, { x: 0.7, y: y + 0.22, w: 0.22, h: 0.22, fill: { color }, line: { color }, objectName: name + "-dot" });
  txt(s, head, { x: 1.05, y: y + 0.15, w: 2.9, h: 0.35, fontSize: 13, bold: true, color: C.text1, objectName: name + "-head" });
  txt(s, big, { x: 0.7, y: y + 0.55, w: 3.3, h: 0.65, fontSize: 36, bold: true, color: C.text2,
    fontFace: THEME.headFontFace, objectName: name + "-big" });
  txt(s, body, { x: 0.7, y: y + 1.2, w: 3.3, h: 0.5, fontSize: 12, color: C.text1, objectName: name + "-body" });
};
lossTile(1.2, HEX.accent3, `${num(L.Jami.yaroqsizlik)} mln`, "Yaroqsizlik · hisobotda ko'rinadi",
  `${pct(L.C.yaroqsizlik / L.Jami.yaroqsizlik * 100)} i C sinfdan; yiliga ${num(L.Jami.yillik_yaroqsizlik / 1000, 1)} mlrd`, "lossExp");
lossTile(3.2, HEX.accent4, `${num(L.Jami.stockout)} mln`, "Stock-out · hisobotda yo'q",
  `${pct(L.A.stockout / L.Jami.stockout * 100)} i A sinfda; yiliga ${num(L.Jami.yillik_stockout / 1000, 1)} mlrd`, "lossSO");
s.addChart(pres.charts.BAR, [
  { name: "Yaroqsizlik", labels: ["A sinf", "B sinf", "C sinf"], values: ["A", "B", "C"].map((k) => Math.round(L[k].yaroqsizlik)) },
  { name: "Stock-out (yo'qotilgan yalpi foyda)", labels: ["A sinf", "B sinf", "C sinf"], values: ["A", "B", "C"].map((k) => Math.round(L[k].stockout)) },
], { x: 4.4, y: 1.2, w: 5.1, h: 3.85, barDir: "col", barGrouping: "clustered", barGapWidthPct: 50,
  chartColors: [HEX.accent3, HEX.accent4], showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: "#,##0", valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
  valAxisMaxVal: 800, showLegend: true, legendPos: "b", ...chartText, objectName: "loss-chart",
  altText: "Oylik yo'qotish, mln so'm: A 25 va 717, B 87 va 78, C 439 va 11" });
s.addNotes(
  `Formulalar texnik topshiriqdan: yo'qotilgan sotuv = sinf daromadi × stock-out × 0,55; yalpi foyda = × 22%. ` +
  `Yaroqsizlik oyiga ${num(L.Jami.yaroqsizlik)} mln — buni buxgalteriya har oy ko'radi. Stock-out oyiga ${num(L.Jami.stockout)} mln — buni hech qaysi hisobot ko'rsatmaydi. ` +
  `Kompaniya ko'rib turganini boshqaradi, shuning uchun kichikroq yo'qotishni kamaytirib, kattarog'ini oshirishga tayyor.`);

// ---------- 4. Ikki reja ----------
pres.addSection({ title: "Qaror" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Qaror" });
s.addText("Moliya rejasi naqd beradi, lekin foydani yeydi", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Oylik jami yo'qotish", labels: ["Hozirgi", "Moliya rejasi (−20%)", "Muqobil reja"],
    values: [now.jami_yoqotish, fin.jami_yoqotish, alt.jami_yoqotish].map(Math.round) },
], { x: 0.5, y: 1.2, w: 4.6, h: 3.85, barDir: "col", barGapWidthPct: 70,
  chartColors: ["6B7780", HEX.accent6, HEX.accent5], showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: "0", valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
  valAxisMaxVal: 1900, showLegend: false, showTitle: true, title: "Oylik jami yo'qotish, mln so'm",
  titleFontSize: 13, titleColor: "1F2A30", ...chartText, objectName: "plans-chart",
  altText: "Oylik jami yo'qotish: hozirgi 1358, moliya rejasi 1654, muqobil reja 804 mln so'm" });

const planCol = (x, head, sub, rows, color, name) => {
  card(s, x, 1.2, 2.05, 3.85, "F2F5F7", name + "-bg");
  txt(s, head, { x: x + 0.15, y: 1.32, w: 1.75, h: 0.35, fontSize: 15, bold: true, color, objectName: name + "-head" });
  txt(s, sub, { x: x + 0.15, y: 1.67, w: 1.75, h: 0.3, fontSize: 11, color: "52514E", objectName: name + "-sub" });
  rows.forEach(([big, label], i) => {
    txt(s, big, { x: x + 0.15, y: 2.1 + i * 0.98, w: 1.75, h: 0.48, fontSize: 24, bold: true, color: C.text2,
      fontFace: THEME.headFontFace, objectName: `${name}-v${i}` });
    txt(s, label, { x: x + 0.15, y: 2.56 + i * 0.98, w: 1.75, h: 0.4, fontSize: 11, color: C.text1, objectName: `${name}-l${i}` });
  });
};
planCol(5.35, "Moliya rejasi", "hamma sinf −20%", [
  [num(fin.naqd_pul), "mln naqd pul, bir marta"],
  [num(fin.sof_natija), "mln oylik sof natija"],
  [`${num(X.moliya_qoplash_oy, 1)} oy`, "da naqd pul yo'qotishga ketadi"],
], HEX.accent6, "planFin");
planCol(7.45, "Muqobil reja", "A +25% · B 0 · C −50%", [
  [num(alt.naqd_pul), "mln naqd pul, bir marta"],
  ["+" + num(alt.sof_natija), "mln oylik sof natija"],
  [`${num(X.farq_qoplash_oy, 1)} oy`, "da naqd farqi qoplanadi"],
], HEX.accent5, "planAlt");
s.addNotes(
  `Qoida texnik topshiriqdan: zaxira 10% kamaysa stock-out 4 foizlik punktga oshadi. ` +
  `Moliya rejasi ${num(fin.naqd_pul)} mln bo'shatadi, lekin A stock-out ${pct(R["Moliya rejasi"].A.stockout_pct, 1)} ga chiqadi va oyiga ${num(-fin.sof_natija)} mln yo'qotamiz — ${num(X.moliya_qoplash_oy, 1)} oyda pul tugaydi. ` +
  `Sinflarga bo'lsak: moliya rejasi C da foydali (${num(R["Moliya rejasi"].C.sof_natija)} mln/oy), A da zararli (${num(R["Moliya rejasi"].A.sof_natija)} mln/oy). ` +
  `Muqobil reja ${num(alt.naqd_pul)} mln bo'shatadi va oyiga ${num(alt.sof_natija)} mln tejaydi.`);

// ---------- 5. Tavsiya ----------
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Qaror" });
txt(s, "TAVSIYA", { x: 0.6, y: 0.25, w: 8.8, h: 0.25, fontSize: 11, bold: true, color: C.accent2, charSpacing: 2, objectName: "kicker" });
s.addText("Zaxirani sinf bo'yicha boshqaring", { placeholder: "title" });
[["A sinf", "+25%", "8FD9B8"], ["B sinf", "0%", "D5E1E3"], ["C sinf", "−50%", "F5A37A"]].forEach(([k, v, col], i) => {
  const x = 0.6 + i * 3.0;
  card(s, x, 1.5, 2.8, 0.75, "1B4A53", `pill${i}`);
  txt(s, k, { x: x + 0.2, y: 1.5, w: 1.2, h: 0.75, fontSize: 16, color: C.background2, valign: "middle", objectName: `pill${i}-k` });
  txt(s, v, { x: x + 1.3, y: 1.5, w: 1.3, h: 0.75, fontSize: 26, bold: true, color: col, align: "right",
    valign: "middle", fontFace: THEME.headFontFace, objectName: `pill${i}-v` });
});
txt(s, "NEGA", { x: 0.6, y: 2.5, w: 4.3, h: 0.3, fontSize: 12, bold: true, color: C.accent2, charSpacing: 2, objectName: "why-h" });
txt(s, [
  { text: `Oylik yo'qotish ${num(alt.sof_natija)} mln kamayadi (yiliga ${num(X.muqobil_yillik / 1000, 1)} mlrd)`, options: { bullet: { type: "number" }, breakLine: true } },
  { text: `Baribir ${num(alt.naqd_pul / 1000, 2)} mlrd naqd pul bo'shaydi`, options: { bullet: { type: "number" }, breakLine: true } },
  { text: `Moliya rejasi bilan naqd farqi ${num(X.farq_qoplash_oy, 1)} oyda qoplanadi`, options: { bullet: { type: "number" } } },
], { x: 0.6, y: 2.85, w: 4.4, h: 1.9, fontSize: 15, color: C.background1, paraSpaceAfter: 8, valign: "top", objectName: "why" });
txt(s, "1 OYDA KUZATAMIZ", { x: 5.4, y: 2.5, w: 4.0, h: 0.3, fontSize: 12, bold: true, color: C.accent2, charSpacing: 2, objectName: "kpi-h" });
[[`A stock-out`, `${pct(S.A.stockout_pct, 1)} → ≤ 10%`], [`C days of cover`, `${num(S.C.days_of_cover)} → ≤ 60 kun`],
 [`Yaroqsizlik, oylik`, `${num(L.Jami.yaroqsizlik)} mln → pasayish`]].forEach(([k, v], i) => {
  const y = 2.85 + i * 0.68;
  card(s, 5.4, y, 4.0, 0.58, "1B4A53", `kpi${i}`);
  txt(s, k, { x: 5.55, y, w: 1.7, h: 0.58, fontSize: 13, color: C.background2, valign: "middle", objectName: `kpi${i}-k` });
  txt(s, v, { x: 7.2, y, w: 2.05, h: 0.58, fontSize: 14, bold: true, color: C.background1, align: "right", valign: "middle", objectName: `kpi${i}-v` });
});
txt(s, `Bekzodning e'tirozi (C stock-out ${pct(S.C.stockout_pct)} → ${pct(R["Muqobil reja"].C.stockout_pct)}): bu oyiga ${num(R["Muqobil reja"].C.stockout - R["Hozirgi holat"].C.stockout)} mln, ` +
  `A da esa ${num(R["Hozirgi holat"].A.stockout - R["Muqobil reja"].A.stockout)} mln tejaladi. C ni ikki bosqichda qisqartiramiz.`, {
  x: 0.6, y: 4.95, w: 8.8, h: 0.4, fontSize: 11, color: "A9C2C6", objectName: "objection" });
s.addNotes(
  `Tavsiya: muqobil reja — A +25%, B o'zgarmaydi, C −50%. Uch raqam: oyiga ${num(alt.sof_natija)} mln tejash; ${num(alt.naqd_pul)} mln naqd pul; ` +
  `moliya rejasi bilan naqd farqi ${num(X.farq_qoplash_oy, 1)} oyda qoplanadi. Kuzatuv: A stock-out, C days of cover, oylik yaroqsizlik — C zaxirasi 1,5–2 oyda yarmiga tushadi, shuning uchun yaroqsizlik kechikib kamayadi. ` +
  `Bekzod A ni qo'llab-quvvatlaydi, C ga qarshi chiqishi mumkin: C dagi qo'shimcha yo'qotish ${num(R["Muqobil reja"].C.stockout - R["Hozirgi holat"].C.stockout)} mln, ` +
  `reja zararga o'tishi uchun bu ta'sir ~11 barobar kuchli bo'lishi kerak. Xavfni kamaytirish: ikki bosqich, muhim C dorilari himoya ro'yxatida, avval bitta shaharda sinov.`);

(async () => {
  await pres.writeFile({ fileName: OUT });
  if (process.env.APPLY_THEME) {
    const { applyTheme } = require(process.env.APPLY_THEME);
    await applyTheme(OUT, THEME);
  }
  console.log("Saqlandi:", OUT);
})();
