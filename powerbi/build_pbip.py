"""
Power BI Project (PBIP) yaratuvchi: semantik model (TMDL) + 3 bo'sh sahifali hisobot.

Chiqadi: powerbi/pbip/Shifo_Apteka.pbip  (Power BI Desktop'da ochiladi)
         powerbi/pbip/Shifo_Apteka.SemanticModel/definition/*.tmdl
         powerbi/pbip/Shifo_Apteka.Report/

Model powerbi/data_model.md va dax_measures.md dagi bilan bir xil. CSV jadvallarining
ustunlari va turlari data/results/*.csv dan avtomatik olinadi, shuning uchun Python
natijalari o'zgarsa, shu skriptni qayta ishga tushirish kifoya.
3 sahifaning vizuallari ham shu yerda yoziladi (PBIR-Legacy report.json). Power BI Desktop
loyihani saqlaganda uni yangi PBIR papka formatiga (Report/definition/) o'tkazadi — repodagi
fayllar shu o'tkazilgan holat. Bu skriptni qayta ishga tushirish powerbi/pbip ni to'liq
qayta yaratadi (Desktop'da qilingan qo'lda o'zgarishlar yo'qoladi).

Ishga tushirish:  python powerbi/build_pbip.py   (loyiha ildizidan)
"""
import json
import os
import stat
import uuid
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi" / "pbip"
NAME = "Shifo_Apteka"
SM = OUT / f"{NAME}.SemanticModel"
RP = OUT / f"{NAME}.Report"
RES = ROOT / "data" / "results"

T = "\t"
NS = uuid.UUID("6f1c1b8e-6a43-4a8b-9a77-3a3c2e0f5a10")  # barqaror lineageTag lar uchun


def tag(*parts) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


def q(name: str) -> str:
    """TMDL nomi: maxsus belgi bo'lsa '...' ichiga, ichidagi ' ikkilanadi."""
    if name.replace("_", "").isalnum() and not name[0].isdigit():
        return name
    return "'" + name.replace("'", "''") + "'"


def m_block(code: str, depth: int) -> str:
    return "\n".join(depth * T + line if line.strip() else "" for line in code.strip("\n").splitlines())


# ---------------------------------------------------------------------------
# Jadval ta'riflari
# ---------------------------------------------------------------------------
PD2TMDL = {"str": ("string", "text"), "object": ("string", "text"),
           "int64": ("int64", "Int64.Type"), "float64": ("double", "type number"),
           "bool": ("boolean", "type logical")}


def csv_columns(file, drop=(), rename=None):
    d = pd.read_csv(RES / file, nrows=50)
    cols = []
    for c, t in d.dtypes.astype(str).items():
        if c in drop:
            continue
        cols.append(((rename or {}).get(c, c), PD2TMDL[t][0]))
    return cols, {c: PD2TMDL[t][1] for c, t in d.dtypes.astype(str).items()}


def typed_step(mtypes: dict, src: str, drop=()) -> str:
    pairs = ", ".join(f'{{"{c}", {t}}}' for c, t in mtypes.items() if t != "text" and c not in drop)
    return f'Table.TransformColumnTypes({src}, {{{pairs}}}, "en-US")'


def csv_table(name, file, filter_expr=None, drop=(), rename=None, extra_steps="", extra_cols=()):
    cols, mtypes = csv_columns(file, drop, rename)
    steps = [f'Source = fnCsv("{file}")']
    last = "Source"
    if filter_expr:
        steps.append(f"Rows = Table.SelectRows({last}, each {filter_expr})"); last = "Rows"
    if drop:
        steps.append(f"Removed = Table.RemoveColumns({last}, {{{', '.join(chr(34)+c+chr(34) for c in drop)}}})"); last = "Removed"
    steps.append(f"Typed = {typed_step(mtypes, last, drop)}"); last = "Typed"
    if rename:
        pairs = ", ".join(f'{{"{a}", "{b}"}}' for a, b in rename.items())
        steps.append(f"Renamed = Table.RenameColumns({last}, {{{pairs}}})"); last = "Renamed"
    if extra_steps:
        steps.append(extra_steps.format(last=last)); last = "Final"
    m = "let\n" + ",\n".join("    " + s for s in steps) + f"\nin\n    {last}"
    return {"name": name, "columns": cols + list(extra_cols), "m": m}


def fmt_for(col, dtype):
    if dtype == "double" and col.endswith("_pct"):
        return "0.0"
    if dtype == "double" and any(k in col for k in ("aylanma", "days_of_cover", "nisbati", "oylari")):
        return "0.0"
    if dtype in ("double", "int64") and col not in ("reyting", "sku_soni", "stockout_kunlari",
                                                    "jami_kunlar", "chegaralangan_oylar", "oy_raqam", "tartib"):
        return "#,0"
    return None


TABLES = [
    {"name": "sotuvlar",
     "columns": [("dorixona_id", "string"), ("sku_id", "string"), ("sinf", "string"), ("oy", "dateTime"),
                 ("daromad", "int64"), ("zaxira_qiymati", "int64"), ("stockout_kunlari", "int64"),
                 ("yaroqsizlik_summasi", "int64")],
     "m": """let
    Source = Sql.Database("localhost", "ShifoApteka"),
    sotuvlar = Source{[Schema = "dbo", Item = "sotuvlar"]}[Data],
    Typed = Table.TransformColumnTypes(sotuvlar, {{"oy", type date}, {"daromad", Int64.Type}, {"zaxira_qiymati", Int64.Type}, {"stockout_kunlari", Int64.Type}, {"yaroqsizlik_summasi", Int64.Type}})
in
    Typed"""},
    csv_table("kpi_dorixona", "kpi_natijalar.csv", filter_expr='[kesim] = "dorixona"',
              drop=("kesim", "tarmoq_oylik_daromad", "tarmoq_ortacha_zaxira", "tarmoq_yaroqsizlik_oylik"),
              rename={"guruh": "dorixona_id"}),
    csv_table("kpi_sinf", "kpi_natijalar.csv", filter_expr='[kesim] <> "dorixona"'),
    csv_table("abc_sku", "abc_natijalar.csv", rename={"abc_sinf": "sinf"}),
    csv_table("abc_sinf", "abc_sinf_xulosa.csv"),
    csv_table("yoqotishlar_oylik", "yoqotishlar.csv",
              filter_expr='Text.StartsWith([davr], "20") and [sinf] <> "Jami"',
              extra_steps='Final = Table.AddColumn({last}, "oy", each Date.FromText([davr] & "-01", "en-US"), type date)',
              extra_cols=[("oy", "dateTime")]),
    csv_table("yoqotishlar_xulosa", "yoqotishlar.csv", filter_expr='not Text.StartsWith([davr], "20")'),
    csv_table("rejalar", "rejalar_taqqoslash.csv"),
    {"name": "dim_sinf",
     "columns": [("sinf", "string"), ("sinf_nomi", "string"), ("tartib", "int64")],
     "m": """let
    Source = #table(type table [sinf = text, sinf_nomi = text, tartib = Int64.Type], {
        {"A", "A — asosiy daromad", 1},
        {"B", "B — o'rta", 2},
        {"C", "C — kam aylanadigan", 3}})
in
    Source""", "sort": {"sinf": "tartib", "sinf_nomi": "tartib"}},
    {"name": "dim_oy",
     "columns": [("oy", "dateTime"), ("oy_nomi", "string"), ("oy_raqam", "int64")],
     "m": """let
    Oylar = {"Yan", "Fev", "Mar", "Apr", "May", "Iyun", "Iyul", "Avg", "Sen", "Okt", "Noy", "Dek"},
    Source = List.Generate(() => #date(2025, 1, 1), each _ <= #date(2025, 12, 1), each Date.AddMonths(_, 1)),
    Tbl = Table.FromList(Source, Splitter.SplitByNothing(), {"oy"}),
    Typed = Table.TransformColumnTypes(Tbl, {{"oy", type date}}),
    Name = Table.AddColumn(Typed, "oy_nomi", each Oylar{Date.Month([oy]) - 1}, type text),
    Num = Table.AddColumn(Name, "oy_raqam", each Date.Month([oy]), Int64.Type)
in
    Num""", "sort": {"oy_nomi": "oy_raqam"}},
    {"name": "dim_dorixona", "columns": [("dorixona_id", "string")],
     "m": """let
    Source = Table.Distinct(Table.SelectColumns(sotuvlar, {"dorixona_id"}))
in
    Source"""},
]

MEASURES = [
    # (nomi, DAX, format, papka)
    ("Stock-out darajasi (%)", "DIVIDE ( SUM ( sotuvlar[stockout_kunlari] ), COUNTROWS ( sotuvlar ) * 30 )", "0.0%", "Majburiy"),
    ("Yaroqsizlik yo'qotishi (so'm)", "DIVIDE ( SUM ( yoqotishlar_oylik[tarmoq_yaroqsizlik_yoqotishi] ), DISTINCTCOUNT ( yoqotishlar_oylik[oy] ) )", "#,0", "Majburiy"),
    ("Yo'qotilgan yalpi foyda (so'm)", "DIVIDE ( SUM ( yoqotishlar_oylik[tarmoq_yoqotilgan_yalpi_foyda] ), DISTINCTCOUNT ( yoqotishlar_oylik[oy] ) )", "#,0", "Majburiy"),
    ("Days of cover", """VAR Oylar = DISTINCTCOUNT ( sotuvlar[oy] )
VAR OrtachaZaxira = DIVIDE ( SUM ( sotuvlar[zaxira_qiymati] ), Oylar )
VAR OylikDaromad = DIVIDE ( SUM ( sotuvlar[daromad] ), Oylar )
RETURN
    DIVIDE ( OrtachaZaxira, OylikDaromad / 30 )""", "0.0", "Majburiy"),
    ("Masshtab", "120 / 15", "0", "Yordamchi"),
    ("Oylik daromad (tarmoq)", "DIVIDE ( SUM ( sotuvlar[daromad] ), DISTINCTCOUNT ( sotuvlar[oy] ) ) * [Masshtab]", "#,0", "Yordamchi"),
    ("Zaxira (tarmoq)", "DIVIDE ( SUM ( sotuvlar[zaxira_qiymati] ), DISTINCTCOUNT ( sotuvlar[oy] ) ) * [Masshtab]", "#,0", "Yordamchi"),
    ("Xizmat darajasi (%)", "1 - [Stock-out darajasi (%)]", "0.0%", "Yordamchi"),
    ("Jami yo'qotish (so'm)", "[Yaroqsizlik yo'qotishi (so'm)] + [Yo'qotilgan yalpi foyda (so'm)]", "#,0", "Yordamchi"),
    ("Ko'rinmas yo'qotish ulushi", "DIVIDE ( [Yo'qotilgan yalpi foyda (so'm)], [Jami yo'qotish (so'm)] )", "0%", "Yordamchi"),
    ("Daromad (namuna)", "SUM ( sotuvlar[daromad] )", "#,0", "Yordamchi"),
    ("Dorixona reytingi", "RANKX ( ALL ( dim_dorixona ), [Daromad (namuna)], , DESC, DENSE )", "0", "Yordamchi"),
    ("Daromad ulushi", "DIVIDE ( SUM ( abc_sinf[daromad_ulushi_pct] ), 100 )", "0.0%", "ABC"),
    ("Zaxira ulushi", "DIVIDE ( SUM ( abc_sinf[zaxira_ulushi_pct] ), 100 )", "0.0%", "ABC"),
    ("Reja: oylik sof natija", "CALCULATE ( SUM ( rejalar[oylik_sof_natija] ), rejalar[sinf] = \"Jami\" )", "#,0", "Rejalar"),
    ("Reja: bo'shaydigan naqd pul", "CALCULATE ( SUM ( rejalar[bosh_naqd_pul] ), rejalar[sinf] = \"Jami\" )", "#,0", "Rejalar"),
    ("Reja: oylik jami yo'qotish", "CALCULATE ( SUM ( rejalar[oylik_jami_yoqotish] ), rejalar[sinf] = \"Jami\" )", "#,0", "Rejalar"),
    ("Naqd pul, mln", "DIVIDE ( [Reja: bo'shaydigan naqd pul], 1e6 )", "#,0", "Rejalar"),
    ("Jami yo'qotish, mln", "DIVIDE ( [Reja: oylik jami yo'qotish], 1e6 )", "#,0", "Rejalar"),
    ("Sof natija, mln", "DIVIDE ( [Reja: oylik sof natija], 1e6 )", "+#,0;-#,0;0", "Rejalar"),
    ("Oylik natija rangi", "IF ( [Reja: oylik sof natija] >= 0, \"#0CA30C\", \"#D03B3B\" )", None, "Rejalar"),
    # 3-sahifa: eng yaxshi / eng past 5 dorixona (bo'sh qatorlar jadvalda ko'rinmaydi)
    ("Past reyting", "RANKX ( ALL ( dim_dorixona ), [Daromad (namuna)], , ASC, DENSE )", "0", "Dorixonalar"),
    ("Top 5: daromad", "IF ( [Dorixona reytingi] <= 5, [Daromad (namuna)] / 1e6 )", "#,0", "Dorixonalar"),
    ("Top 5: days of cover", "IF ( [Dorixona reytingi] <= 5, [Days of cover] )", "0.0", "Dorixonalar"),
    ("Top 5: stock-out", "IF ( [Dorixona reytingi] <= 5, [Stock-out darajasi (%)] )", "0.0%", "Dorixonalar"),
    ("Past 5: daromad", "IF ( [Past reyting] <= 5, [Daromad (namuna)] / 1e6 )", "#,0", "Dorixonalar"),
    ("Past 5: days of cover", "IF ( [Past reyting] <= 5, [Days of cover] )", "0.0", "Dorixonalar"),
    ("Past 5: stock-out", "IF ( [Past reyting] <= 5, [Stock-out darajasi (%)] )", "0.0%", "Dorixonalar"),
]

RELATIONSHIPS = [  # (ko'p tomoni, bir tomoni)
    ("sotuvlar.sinf", "dim_sinf.sinf"), ("abc_sinf.sinf", "dim_sinf.sinf"),
    ("abc_sku.sinf", "dim_sinf.sinf"), ("yoqotishlar_oylik.sinf", "dim_sinf.sinf"),
    ("sotuvlar.oy", "dim_oy.oy"), ("yoqotishlar_oylik.oy", "dim_oy.oy"),
    ("sotuvlar.dorixona_id", "dim_dorixona.dorixona_id"),
    ("kpi_dorixona.dorixona_id", "dim_dorixona.dorixona_id"),
]


# ---------------------------------------------------------------------------
# TMDL yozuvchilar
# ---------------------------------------------------------------------------
def table_tmdl(t) -> str:
    n = t["name"]
    lines = [f"table {q(n)}", f"{T}lineageTag: {tag('t', n)}", ""]
    for col, dtype in t["columns"]:
        lines += [f"{T}column {q(col)}", f"{T*2}dataType: {dtype}"]
        if dtype == "dateTime":
            lines.append(f"{T*2}formatString: yyyy-mm-dd")
        elif (f := fmt_for(col, dtype)):
            lines.append(f"{T*2}formatString: {f}")
        lines += [f"{T*2}lineageTag: {tag('c', n, col)}",
                  f"{T*2}summarizeBy: {'sum' if dtype in ('int64', 'double') and fmt_for(col, dtype) == '#,0' else 'none'}",
                  f"{T*2}sourceColumn: {col}"]
        if col in t.get("sort", {}):
            lines.append(f"{T*2}sortByColumn: {t['sort'][col]}")
        if dtype == "dateTime":
            lines += ["", f"{T*2}annotation UnderlyingDateTimeDataType = Date"]
        lines += ["", f"{T*2}annotation SummarizationSetBy = Automatic", ""]
    lines += [f"{T}partition {q(n)} = m", f"{T*2}mode: import", f"{T*2}source =", m_block(t["m"], 4), "",
              f"{T}annotation PBI_ResultType = Table", ""]
    return "\n".join(lines)


def measures_tmdl() -> str:
    n = "_Olchovlar"
    lines = [f"table {n}", f"{T}lineageTag: {tag('t', n)}", ""]
    for name, dax, fmt, folder in MEASURES:
        if "\n" in dax:
            lines += [f"{T}measure {q(name)} = ```", m_block(dax, 3), f"{T*3}```"]
        else:
            lines.append(f"{T}measure {q(name)} = {dax}")
        if fmt:
            lines.append(f"{T*2}formatString: {fmt}")
        lines += [f"{T*2}displayFolder: {folder}", f"{T*2}lineageTag: {tag('m', name)}", ""]
    lines += [f"{T}column Qiymat", f"{T*2}dataType: string", f"{T*2}isHidden",
              f"{T*2}lineageTag: {tag('c', n, 'Qiymat')}", f"{T*2}summarizeBy: none",
              f"{T*2}sourceColumn: Qiymat", "", f"{T*2}annotation SummarizationSetBy = Automatic", "",
              f"{T}partition {n} = m", f"{T*2}mode: import", f"{T*2}source =",
              m_block('let\n    Source = #table(type table [Qiymat = text], {})\nin\n    Source', 4), "",
              f"{T}annotation PBI_ResultType = Table", ""]
    return "\n".join(lines)


def expressions_tmdl() -> str:
    path = str(ROOT).replace('"', '""')
    fn = """(fileName as text) as table =>
let
    Source = Csv.Document(
        File.Contents(ProjectPath & "\\data\\results\\" & fileName),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true])
in
    Headers"""
    return "\n".join([
        f'expression ProjectPath = "{path}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        f"{T}lineageTag: {tag('e', 'ProjectPath')}", "",
        f"{T}annotation PBI_ResultType = Text", "",
        "expression fnCsv =", m_block(fn, 2),
        f"{T}lineageTag: {tag('e', 'fnCsv')}", "",
        f"{T}annotation PBI_ResultType = Function", ""])


def relationships_tmdl() -> str:
    out = []
    for a, b in RELATIONSHIPS:
        out += [f"relationship {tag('r', a, b)}", f"{T}fromColumn: {a}", f"{T}toColumn: {b}", ""]
    return "\n".join(out)


def model_tmdl(table_names) -> str:
    order = ["ProjectPath", "fnCsv"] + table_names
    lines = ["model Model", f"{T}culture: en-US", f"{T}defaultPowerBIDataSourceVersion: powerBI_V3",
             f"{T}sourceQueryCulture: en-US", f"{T}dataAccessOptions", f"{T*2}legacyRedirects",
             f"{T*2}returnErrorValuesAsNull", "",
             f"annotation PBI_QueryOrder = {json.dumps(order)}", "",
             "annotation __PBI_TimeIntelligenceEnabled = 0", ""]
    lines += [f"ref table {q(n)}" for n in table_names] + [""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Hisobot vizuallari (PBIR-Legacy report.json, 1280 x 720 sahifalar)
# ---------------------------------------------------------------------------
M = "_Olchovlar"
COL = {"daromad": "#2A78D6", "zaxira": "#1BAF7A", "yaroq": "#EB6834", "stockout": "#6250D6"}


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def s(text):  # matn literal
    return lit("'" + text.replace("'", "''") + "'")


def meas(name):
    return ("measure", M, name)


def col(table, name, agg=None):
    return ("agg" if agg is not None else "column", table, name, agg)


def _select(field, aliases):
    kind, table = field[0], field[1]
    alias = aliases.setdefault(table, f"t{len(aliases)}")
    src = {"SourceRef": {"Source": alias}}
    if kind == "measure":
        return {"Measure": {"Expression": src, "Property": field[2]},
                "Name": f"{table}.{field[2]}", "NativeReferenceName": field[2]}
    if kind == "column":
        return {"Column": {"Expression": src, "Property": field[2]},
                "Name": f"{table}.{field[2]}", "NativeReferenceName": field[2]}
    return {"Aggregation": {"Expression": {"Column": {"Expression": src, "Property": field[2]}},
                            "Function": field[3]},
            "Name": f"Sum({table}.{field[2]})", "NativeReferenceName": field[2]}


def visual(vtype, x, y, w, h, roles=None, title=None, objects=None, order_by=None, vc_extra=None,
           names=None):
    """Bitta vizual konteyner. roles: {"Category": [field], "Y": [field, ...]}."""
    name = tag("v", vtype, str(x), str(y))[:20].replace("-", "")
    sv = {"visualType": vtype, "drillFilterOtherVisuals": True}
    if roles:
        aliases, selects, proj = {}, [], {}
        for role, fields in roles.items():
            proj[role] = []
            for i, f in enumerate(fields):
                sel = _select(f, aliases)
                if sel["Name"] not in [x_["Name"] for x_ in selects]:
                    selects.append(sel)
                p = {"queryRef": sel["Name"]}
                if role in ("Category", "Rows") and i == 0:
                    p["active"] = True
                proj[role].append(p)
        q = {"Version": 2, "From": [{"Name": a, "Entity": t, "Type": 0} for t, a in aliases.items()],
             "Select": selects}
        if order_by:
            sel = _select(order_by, aliases)
            key = {k: v for k, v in sel.items() if k not in ("Name", "NativeReferenceName")}
            q["OrderBy"] = [{"Direction": 2, "Expression": key}]
            q["From"] = [{"Name": a, "Entity": t, "Type": 0} for t, a in aliases.items()]
        sv["projections"] = proj
        if names:  # ustun sarlavhalari: {maydon nomi: ko'rinadigan nom}
            sv["columnProperties"] = {sel["Name"]: {"displayName": names[sel["NativeReferenceName"]]}
                                      for sel in selects if sel["NativeReferenceName"] in names}
        sv["prototypeQuery"] = q
    if objects:
        sv["objects"] = objects
    vc = {}
    if title is not None:
        vc["title"] = [{"properties": {"show": lit("true"), "text": s(title)}}]
    if vc_extra:
        vc.update(vc_extra)
    if vc:
        sv["vcObjects"] = vc
    cfg = {"name": name, "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h}}],
           "singleVisual": sv}
    return {"x": x, "y": y, "z": 0, "width": w, "height": h, "config": json.dumps(cfg, ensure_ascii=False),
            "filters": "[]"}


def textbox(x, y, w, h, runs):
    """runs: [(matn, o'lcham_pt, qalin, rang)] — har biri alohida paragraf."""
    paragraphs = [{"textRuns": [{"value": t, "textStyle": {"fontSize": f"{pt}pt",
                                                             **({"fontWeight": "bold"} if bold else {}),
                                                             "color": color}}]}
                  for t, pt, bold, color in runs]
    return visual("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": paragraphs}}]})


def series_colors(pairs):
    return [{"properties": {"fill": {"solid": {"color": lit(f"'{c}'")}}},
             "selector": {"metadata": f"{M}.{n}" if "." not in n else n}} for n, c in pairs]


def widths(cols):
    """Aniq ustun kengligi (px). Berilmasa, PDF eksportida ustunlar "1…" bo'lib qirqiladi."""
    return [{"properties": {"value": lit(f"{w}D")}, "selector": {"metadata": q}} for q, w in cols.items()]


def one_color(c):
    return [{"properties": {"fill": {"solid": {"color": lit(f"'{c}'")}}}}]


LABELS = [{"properties": {"show": lit("true")}}]
NO_TOTAL = [{"properties": {"totals": lit("false")}}]
INK, MUTED = "#12343B", "#52514E"


def page1():
    return [
        textbox(20, 8, 1240, 72, [
            ("Umumiy manzara: zaxira C sinfda ortiqcha, A sinfda yetishmaydi", 18, True, INK),
            ("Tarmoq (120 dorixona = 15 dorixonalik namuna × 8), oylik, so'm · 2025", 10, False, MUTED)]),
        visual("card", 20, 90, 250, 105, {"Values": [meas("Oylik daromad (tarmoq)")]}, "Oylik daromad, mlrd so'm",
               {"labels": [{"properties": {"labelDisplayUnits": lit("1000000000D"), "labelPrecision": lit("1L")}}]}),
        visual("card", 280, 90, 250, 105, {"Values": [meas("Zaxira (tarmoq)")]}, "Zaxira, mlrd so'm",
               {"labels": [{"properties": {"labelDisplayUnits": lit("1000000000D"), "labelPrecision": lit("1L")}}]}),
        visual("card", 540, 90, 250, 105, {"Values": [meas("Yaroqsizlik yo'qotishi (so'm)")]},
               "Yaroqsizlik, mln/oy (ko'rinadi)",
               {"labels": [{"properties": {"labelDisplayUnits": lit("1000000D"), "color": {"solid": {"color": lit(f"'{COL['yaroq']}'")}}}}]}),
        visual("card", 800, 90, 250, 105, {"Values": [meas("Yo'qotilgan yalpi foyda (so'm)")]},
               "Stock-out, mln/oy (ko'rinmaydi)",
               {"labels": [{"properties": {"labelDisplayUnits": lit("1000000D"), "color": {"solid": {"color": lit(f"'{COL['stockout']}'")}}}}]}),
        visual("slicer", 1060, 90, 200, 105, {"Values": [col("dim_oy", "oy_nomi")]}, None,
               {"data": [{"properties": {"mode": s("Dropdown")}}]}, names={"oy_nomi": "Oy"}),
        visual("lineChart", 20, 210, 610, 245, {"Category": [col("dim_oy", "oy_nomi")],
                                                "Y": [meas("Oylik daromad (tarmoq)")]},
               "Oylik daromad dinamikasi, tarmoq",
               {"dataPoint": one_color(COL["daromad"]),
                "valueAxis": [{"properties": {"labelDisplayUnits": lit("1000000000D")}}]}),
        visual("clusteredColumnChart", 20, 465, 610, 245,
               {"Category": [col("dim_oy", "oy_nomi")],
                "Y": [meas("Yaroqsizlik yo'qotishi (so'm)"), meas("Yo'qotilgan yalpi foyda (so'm)")]},
               "Ikki yo'qotish har oy, mln so'm",
               {"dataPoint": series_colors([("Yaroqsizlik yo'qotishi (so'm)", COL["yaroq"]),
                                            ("Yo'qotilgan yalpi foyda (so'm)", COL["stockout"])]),
                "valueAxis": [{"properties": {"labelDisplayUnits": lit("1000000D")}}],
                "legend": [{"properties": {"show": lit("true"), "position": s("Top")}}]}),
        visual("clusteredBarChart", 650, 210, 610, 245,
               {"Category": [col("rejalar", "reja")], "Y": [meas("Reja: oylik sof natija")]},
               "Oylik sof natija hozirgi holatga nisbatan, mln so'm",
               {"labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1000000D")}}],
                "dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": {"Measure": {
                    "Expression": {"SourceRef": {"Entity": M}}, "Property": "Oylik natija rangi"}}}}}},
                    "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
                "valueAxis": [{"properties": {"labelDisplayUnits": lit("1000000D")}}]}),
        visual("tableEx", 650, 465, 610, 245,
               {"Values": [col("rejalar", "reja"), meas("Naqd pul, mln"),
                           meas("Jami yo'qotish, mln"), meas("Sof natija, mln")]},
               "Ikki reja: naqd pul va oylik natija, mln so'm",
               {"total": NO_TOTAL, "columnWidth": widths({"rejalar.reja": 120, f"{M}.Naqd pul, mln": 200,
                                                          f"{M}.Jami yo'qotish, mln": 150,
                                                          f"{M}.Sof natija, mln": 120})},
               names={"reja": "Reja", "Naqd pul, mln": "Bo'shaydigan naqd pul (bir marta)",
                      "Jami yo'qotish, mln": "Oylik jami yo'qotish",
                      "Sof natija, mln": "Oylik sof natija"}),
    ]


def page2():
    return [
        textbox(20, 8, 1240, 62, [
            ("ABC sinflari: zaxira daromadga teskari taqsimlangan", 18, True, INK),
            ("A daromadning 78% ini beradi va zaxiraning 33% ini oladi; C 5% beradi va 38% oladi", 10, False, MUTED)]),
        visual("clusteredBarChart", 20, 80, 620, 380,
               {"Category": [col("dim_sinf", "sinf_nomi")], "Y": [meas("Daromad ulushi"), meas("Zaxira ulushi")]},
               "Daromad ulushi va zaxira ulushi",
               {"dataPoint": series_colors([("Daromad ulushi", COL["daromad"]), ("Zaxira ulushi", COL["zaxira"])]),
                "labels": LABELS, "legend": [{"properties": {"show": lit("true"), "position": s("Top")}}]}),
        visual("clusteredColumnChart", 660, 80, 600, 185,
               {"Category": [col("dim_sinf", "sinf")], "Y": [meas("Stock-out darajasi (%)")]},
               "Qayerda tovar tugaydi: stock-out darajasi",
               {"dataPoint": one_color(COL["stockout"]), "labels": LABELS}),
        visual("clusteredColumnChart", 660, 275, 600, 185,
               {"Category": [col("dim_sinf", "sinf")], "Y": [col("abc_sinf", "yaroqsizlik_darajasi_pct", 0)]},
               "Qayerda tovar buziladi: oylik yaroqsizlik, %",
               {"dataPoint": one_color(COL["yaroq"]), "labels": LABELS}),
        visual("clusteredColumnChart", 20, 475, 400, 235,
               {"Category": [col("dim_sinf", "sinf")], "Y": [meas("Days of cover")]},
               "Zaxira necha kunga yetadi (days of cover)",
               {"dataPoint": one_color(INK), "labels": LABELS}),
        visual("tableEx", 440, 475, 820, 235,
               {"Values": [col("abc_sinf", "sinf"), col("abc_sinf", "sku_soni"),
                           col("abc_sinf", "daromad_ulushi_pct"), col("abc_sinf", "zaxira_ulushi_pct"),
                           col("abc_sinf", "zaxira_daromad_nisbati"), col("abc_sinf", "stockout_darajasi_pct"),
                           col("abc_sinf", "yaroqsizlik_darajasi_pct")]},
               "ABC jadvali (Python natijasi, %)",
               {"total": NO_TOTAL, "columnWidth": widths({
                   "abc_sinf.sinf": 60, "abc_sinf.sku_soni": 60, "abc_sinf.daromad_ulushi_pct": 120,
                   "abc_sinf.zaxira_ulushi_pct": 110, "abc_sinf.zaxira_daromad_nisbati": 140,
                   "abc_sinf.stockout_darajasi_pct": 100, "abc_sinf.yaroqsizlik_darajasi_pct": 110})},
               names={"sinf": "Sinf", "sku_soni": "SKU", "daromad_ulushi_pct": "Daromad ulushi",
                      "zaxira_ulushi_pct": "Zaxira ulushi", "zaxira_daromad_nisbati": "Zaxira ÷ daromad",
                      "stockout_darajasi_pct": "Stock-out", "yaroqsizlik_darajasi_pct": "Yaroqsizlik"}),
    ]


def page3():
    return [
        textbox(20, 8, 1240, 62, [
            ("Dorixonalar: muammo dorixonada emas, sinfda", 18, True, INK),
            ("Namuna qiymatlari (bitta dorixona, yillik daromad). Har dorixonada C zaxirasi ~94 kunga, A ~6 kunga yetadi",
             10, False, MUTED)]),
        visual("clusteredBarChart", 20, 80, 400, 630,
               {"Category": [col("dim_dorixona", "dorixona_id")], "Y": [meas("Daromad (namuna)")]},
               "Dorixonalar reytingi: yillik daromad, mlrd so'm",
               {"dataPoint": one_color(COL["daromad"]),
                "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1000000000D"),
                                           "labelPrecision": lit("1L")}}]},
               order_by=meas("Daromad (namuna)")),
        visual("tableEx", 440, 80, 400, 210,
               {"Values": [col("dim_dorixona", "dorixona_id"), meas("Top 5: daromad"),
                           meas("Top 5: days of cover"), meas("Top 5: stock-out")]},
               "Eng yaxshi 5 dorixona",
               {"total": NO_TOTAL, "columnWidth": widths({
                   "dim_dorixona.dorixona_id": 80, f"{M}.Top 5: daromad": 110,
                   f"{M}.Top 5: days of cover": 60, f"{M}.Top 5: stock-out": 90})},
               order_by=meas("Top 5: daromad"),
               names={"dorixona_id": "Dorixona", "Top 5: daromad": "Daromad, mln",
                      "Top 5: days of cover": "Kun", "Top 5: stock-out": "Stock-out"}),
        visual("tableEx", 860, 80, 400, 210,
               {"Values": [col("dim_dorixona", "dorixona_id"), meas("Past 5: daromad"),
                           meas("Past 5: days of cover"), meas("Past 5: stock-out")]},
               "Eng past 5 dorixona",
               {"total": NO_TOTAL, "columnWidth": widths({
                   "dim_dorixona.dorixona_id": 80, f"{M}.Past 5: daromad": 110,
                   f"{M}.Past 5: days of cover": 60, f"{M}.Past 5: stock-out": 90})},
               order_by=meas("Past 5: daromad"),
               names={"dorixona_id": "Dorixona", "Past 5: daromad": "Daromad, mln",
                      "Past 5: days of cover": "Kun", "Past 5: stock-out": "Stock-out"}),
        visual("clusteredBarChart", 440, 305, 400, 405,
               {"Category": [col("dim_dorixona", "dorixona_id")], "Y": [meas("Days of cover")]},
               "Days of cover: dorixona bo'yicha, kun",
               {"dataPoint": one_color(INK), "labels": LABELS}, order_by=meas("Days of cover")),
        visual("pivotTable", 860, 305, 400, 405,
               {"Rows": [col("dim_dorixona", "dorixona_id")], "Columns": [col("dim_sinf", "sinf")],
                "Values": [meas("Days of cover")]},
               "Days of cover: dorixona × sinf, kun", names={"dorixona_id": "Dorixona"},
               objects={"subTotals": [{"properties": {"rowSubtotals": lit("false"), "columnSubtotals": lit("false")}}],
                # kenglik berilmasa 22.8 / 94.6 qiymatlari "2…" / "9…" bo'lib qirqiladi
                "columnWidth": widths({f"{M}.Days of cover": 80, "dim_dorixona.dorixona_id": 90})}),
    ]


def report_sections():
    pages = [("Umumiy manzara", page1()), ("ABC sinflari", page2()), ("Dorixonalar", page3())]
    return [{"config": "{}", "displayName": p, "displayOption": 1, "filters": "[]", "height": 720.0,
             "name": f"ReportSection{i + 1}", "ordinal": i, "visualContainers": v, "width": 1280.0}
            for i, (p, v) in enumerate(pages)]


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8")


def _clean(folder: Path):
    """Eski PBIP ni o'chiradi. Desktop ba'zi papkalarni ReadOnly qiladi; boshqa jarayon band
    qilgan bo'sh papka qolishi mumkin — u zararsiz (git bo'sh papkani saqlamaydi)."""
    for root, dirs, files in os.walk(folder, topdown=False):
        for f in files:
            fp = os.path.join(root, f)
            os.chmod(fp, stat.S_IWRITE)
            os.remove(fp)
        for d in dirs:
            dp = os.path.join(root, d)
            os.chmod(dp, stat.S_IWRITE)
            try:
                os.rmdir(dp)
            except OSError:
                pass


def build():
    if OUT.exists():
        _clean(OUT)
    d = SM / "definition"
    names = [t["name"] for t in TABLES] + ["_Olchovlar"]
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    write(d / "model.tmdl", model_tmdl(names))
    write(d / "expressions.tmdl", expressions_tmdl())
    write(d / "relationships.tmdl", relationships_tmdl())
    for t in TABLES:
        write(d / "tables" / f"{t['name']}.tmdl", table_tmdl(t))
    write(d / "tables" / "_Olchovlar.tmdl", measures_tmdl())
    write(SM / "definition.pbism", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "settings": {}}, indent=2))

    # Hisobot: PBIR-Legacy (bitta report.json), 3 sahifa vizuallar bilan
    sections = report_sections()
    write(RP / "report.json", json.dumps({
        "config": json.dumps({"version": "5.43", "themeCollection": {}, "activeSectionIndex": 0}),
        "layoutOptimization": 0, "resourcePackages": [], "sections": sections}, ensure_ascii=False, indent=2))
    write(RP / "definition.pbir", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/1.0.0/schema.json",
        "version": "1.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}}, indent=2))
    write(OUT / f"{NAME}.pbip", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}}, indent=2))
    write(OUT / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    print("Yaratildi:", OUT)
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print("  ", p.relative_to(OUT))


if __name__ == "__main__":
    build()
