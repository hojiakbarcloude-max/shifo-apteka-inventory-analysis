"""
Power BI Project (PBIP) yaratuvchi: semantik model (TMDL) + 3 bo'sh sahifali hisobot.

Chiqadi: powerbi/pbip/Shifo_Apteka.pbip  (Power BI Desktop'da ochiladi)
         powerbi/pbip/Shifo_Apteka.SemanticModel/definition/*.tmdl
         powerbi/pbip/Shifo_Apteka.Report/

Model powerbi/data_model.md va dax_measures.md dagi bilan bir xil. CSV jadvallarining
ustunlari va turlari data/results/*.csv dan avtomatik olinadi, shuning uchun Python
natijalari o'zgarsa, shu skriptni qayta ishga tushirish kifoya.
Vizuallar avtomatik yaratilmaydi — ular dashboard_guide.md bo'yicha Desktop'da qo'shiladi.

Ishga tushirish:  python powerbi/build_pbip.py   (loyiha ildizidan)
"""
import json
import shutil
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
    ("Oylik natija rangi", "IF ( [Reja: oylik sof natija] >= 0, \"#0CA30C\", \"#D03B3B\" )", None, "Rejalar"),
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


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8")


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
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

    # Hisobot: PBIR-Legacy (bitta report.json), 3 bo'sh sahifa
    pages = ["Umumiy manzara", "ABC sinflari", "Dorixonalar"]
    sections = [{"config": "{}", "displayName": p, "displayOption": 1, "filters": "[]",
                 "height": 720.0, "name": f"ReportSection{i + 1}", "ordinal": i,
                 "visualContainers": [], "width": 1280.0} for i, p in enumerate(pages)]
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
