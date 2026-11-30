"""
Hisobot va taqdimot uchun grafiklar (PNG) va raqamlar (JSON).

Kiradi : data/results/*.csv  (shifo_apteka_analysis.py natijalari)
Chiqadi: reports/figures/*.png, reports/build/numbers.json

Hujjatlarga raqam qo'lda yozilmaydi: .docx va .pptx yaratuvchi skriptlar
numbers.json dan o'qiydi, shuning uchun CSV, hisobot va slaydlar doim bir xil.

Ishga tushirish:  python python/make_report_assets.py   (loyiha ildizidan)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "data" / "results"
FIG = ROOT / "reports" / "figures"
BUILD = ROOT / "reports" / "build"

# Rang = ma'no (rang ko'rlik tekshiruvidan o'tgan juftliklar)
COL = {"daromad": "#2a78d6", "zaxira": "#1baf7a",
       "yaroqsizlik": "#eb6834", "stockout": "#6250d6",
       "good": "#0ca30c", "bad": "#d03b3b"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.edgecolor": GRID,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False})


def load():
    kpi = pd.read_csv(RES / "kpi_natijalar.csv")
    abc = pd.read_csv(RES / "abc_sinf_xulosa.csv").set_index("sinf")
    los = pd.read_csv(RES / "yoqotishlar.csv")
    pl = pd.read_csv(RES / "rejalar_taqqoslash.csv")
    return kpi, abc, los, pl


def grouped_bars(ax, cats, series, fmt, legend_loc="lower right"):
    """Gorizontal guruhlangan ustunlar, har bir ustun yonida qiymat."""
    n, h = len(series), 0.36
    for i, (name, vals, color) in enumerate(series):
        y = [c + (i - (n - 1) / 2) * (h + 0.04) for c in range(len(cats))]
        bars = ax.barh(y, vals, height=h, color=color, label=name)
        for b, v in zip(bars, vals):
            ax.text(b.get_width(), b.get_y() + h / 2, " " + fmt(v), va="center",
                    color=INK, fontsize=9)
    ax.set_yticks(range(len(cats)), cats)
    ax.invert_yaxis()
    ax.xaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc=legend_loc)


def chart_abc(abc):
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=200)
    cats = ["A (12 SKU)", "B (18 SKU)", "C (30 SKU)"]
    grouped_bars(ax, cats, [
        ("Daromad ulushi", abc["daromad_ulushi_pct"].values, COL["daromad"]),
        ("Zaxira ulushi", abc["zaxira_ulushi_pct"].values, COL["zaxira"])],
        lambda v: f"{v:.1f}%")
    ax.set_xlim(0, 92)
    ax.set_title("Daromad ulushi va zaxira ulushi, ABC sinflari", loc="left", color=INK)
    fig.tight_layout()
    fig.savefig(FIG / "abc_daromad_zaxira.png")
    plt.close(fig)


def chart_losses(o):
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=200)
    o = o.loc[["A", "B", "C"]]
    grouped_bars(ax, ["A sinf", "B sinf", "C sinf"], [
        ("Yaroqsizlik (hisobotda ko'rinadi)", o["tarmoq_yaroqsizlik_yoqotishi"].values / 1e6,
         COL["yaroqsizlik"]),
        ("Stock-out: yo'qotilgan yalpi foyda (ko'rinmaydi)",
         o["tarmoq_yoqotilgan_yalpi_foyda"].values / 1e6, COL["stockout"])],
        lambda v: f"{v:,.0f}".replace(",", " "), legend_loc="center right")
    ax.set_xlim(0, 900)
    ax.set_xlabel("mln so'm / oy, tarmoq")
    ax.set_title("Ikki yo'qotish sinflar bo'yicha", loc="left", color=INK)
    fig.tight_layout()
    fig.savefig(FIG / "ikki_yoqotish.png")
    plt.close(fig)


def chart_plans(pl):
    j = pl[(pl["sinf"] == "Jami") & (pl["reja"] != "Hozirgi holat")].set_index("reja")
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.8), dpi=200)
    for ax, col, title in [(axes[0], "bosh_naqd_pul", "Bir martalik naqd pul, mln so'm"),
                           (axes[1], "oylik_sof_natija", "Oylik sof natija, mln so'm")]:
        vals = j[col] / 1e6
        colors = [COL["daromad"]] * 2 if col == "bosh_naqd_pul" else \
                 [COL["good"] if v >= 0 else COL["bad"] for v in vals]
        bars = ax.bar(vals.index, vals.values, color=colors, width=0.55)
        for b, v in zip(bars, vals.values):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:+,.0f}".replace(",", " ")
                    if col == "oylik_sof_natija" else f"{v:,.0f}".replace(",", " "),
                    ha="center", va="bottom" if v >= 0 else "top", color=INK, fontsize=9)
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.set_title(title, loc="left", color=INK, fontsize=10)
        ax.yaxis.grid(True, color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.margins(y=0.18)
    fig.tight_layout()
    fig.savefig(FIG / "ikki_reja.png")
    plt.close(fig)


def chart_monthly(los):
    m = los[los["davr"].str.match(r"\d{4}-\d{2}") & (los["sinf"] == "Jami")]
    fig, ax = plt.subplots(figsize=(7, 2.8), dpi=200)
    oylar = ["Yan", "Fev", "Mar", "Apr", "May", "Iyun", "Iyul", "Avg", "Sen", "Okt", "Noy", "Dek"]
    x = [oylar[int(d[5:7]) - 1] for d in m["davr"]]
    for col, name, c in [("tarmoq_yoqotilgan_yalpi_foyda", "Stock-out (ko'rinmaydi)", COL["stockout"]),
                         ("tarmoq_yaroqsizlik_yoqotishi", "Yaroqsizlik (ko'rinadi)", COL["yaroqsizlik"])]:
        ax.plot(x, m[col] / 1e6, color=c, lw=2, marker="o", ms=4, label=name)
    ax.set_ylim(0, 1000)
    ax.set_ylabel("mln so'm, tarmoq")
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("Ikki yo'qotish oyma-oy, 2025", loc="left", color=INK)
    fig.tight_layout()
    fig.savefig(FIG / "yoqotish_oylik.png")
    plt.close(fig)


def numbers(kpi, abc, los, pl) -> dict:
    """Hujjatlar uchun barcha raqamlar (so'm qiymatlar mln da, tarmoq, oylik)."""
    k = kpi[kpi["kesim"].isin(["umumiy", "sinf"])].set_index("guruh")
    o = los[los["davr"] == "Oylik o'rtacha"].set_index("sinf")
    y = los[los["davr"] == "Yillik"].set_index("sinf")
    p = pl.set_index(["reja", "sinf"])
    d = kpi[kpi["kesim"] == "dorixona"]
    mln = lambda v: round(float(v) / 1e6, 1)
    out = {
        "umumiy": {
            "oylik_daromad": mln(k.loc["Tarmoq namunasi", "tarmoq_oylik_daromad"]),
            "zaxira": mln(k.loc["Tarmoq namunasi", "tarmoq_ortacha_zaxira"]),
            "stockout_pct": round(k.loc["Tarmoq namunasi", "stockout_darajasi_pct"], 1),
            "days_of_cover": round(k.loc["Tarmoq namunasi", "days_of_cover"], 1),
            "aylanma": round(k.loc["Tarmoq namunasi", "zaxira_aylanmasi"], 1),
            "dorixona_doc_min": round(d["days_of_cover"].min(), 1),
            "dorixona_doc_max": round(d["days_of_cover"].max(), 1),
            "dorixona_max_min": round(d["yillik_daromad"].max() / d["yillik_daromad"].min(), 2),
        },
        "sinf": {}, "yoqotish": {}, "reja": {},
    }
    for s in "ABC":
        out["sinf"][s] = {
            "sku": int(abc.loc[s, "sku_soni"]),
            "daromad_ulushi": round(abc.loc[s, "daromad_ulushi_pct"], 1),
            "zaxira_ulushi": round(abc.loc[s, "zaxira_ulushi_pct"], 1),
            "nisbat": round(abc.loc[s, "zaxira_daromad_nisbati"], 2),
            "stockout_pct": round(abc.loc[s, "stockout_darajasi_pct"], 1),
            "yaroqsizlik_pct": round(abc.loc[s, "yaroqsizlik_darajasi_pct"], 2),
            "days_of_cover": round(abc.loc[s, "days_of_cover"], 1),
            "aylanma": round(k.loc[s, "zaxira_aylanmasi"], 1),
            "oylik_daromad": mln(k.loc[s, "tarmoq_oylik_daromad"]),
            "zaxira": mln(k.loc[s, "tarmoq_ortacha_zaxira"]),
        }
    for s in ["A", "B", "C", "Jami"]:
        out["yoqotish"][s] = {
            "yaroqsizlik": mln(o.loc[s, "tarmoq_yaroqsizlik_yoqotishi"]),
            "stockout": mln(o.loc[s, "tarmoq_yoqotilgan_yalpi_foyda"]),
            "jami": mln(o.loc[s, "tarmoq_jami_yoqotish"]),
            "yillik_yaroqsizlik": mln(y.loc[s, "tarmoq_yaroqsizlik_yoqotishi"]),
            "yillik_stockout": mln(y.loc[s, "tarmoq_yoqotilgan_yalpi_foyda"]),
        }
    for r in ["Hozirgi holat", "Moliya rejasi", "Muqobil reja"]:
        out["reja"][r] = {s: {
            "zaxira_ozgarishi_pct": round(p.loc[(r, s), "zaxira_ozgarishi_pct"], 1),
            "zaxira": mln(p.loc[(r, s), "zaxira_qiymati"]),
            "naqd_pul": mln(p.loc[(r, s), "bosh_naqd_pul"]),
            "stockout_pct": round(p.loc[(r, s), "stockout_darajasi_pct"], 1),
            "yaroqsizlik": mln(p.loc[(r, s), "oylik_yaroqsizlik_yoqotishi"]),
            "stockout": mln(p.loc[(r, s), "oylik_stockout_yoqotishi"]),
            "jami_yoqotish": mln(p.loc[(r, s), "oylik_jami_yoqotish"]),
            "sof_natija": mln(p.loc[(r, s), "oylik_sof_natija"]),
        } for s in ["A", "B", "C", "Jami"]}
    f = out["reja"]["Moliya rejasi"]["Jami"]
    m = out["reja"]["Muqobil reja"]["Jami"]
    out["xulosa"] = {
        "moliya_qoplash_oy": round(f["naqd_pul"] / -f["sof_natija"], 1),
        "naqd_farq": round(f["naqd_pul"] - m["naqd_pul"], 0),
        "oylik_farq": round(m["sof_natija"] - f["sof_natija"], 0),
        "farq_qoplash_oy": round((f["naqd_pul"] - m["naqd_pul"])
                                 / (m["sof_natija"] - f["sof_natija"]), 1),
        "muqobil_yillik": round(m["sof_natija"] * 12, 0),
        "moliya_yillik": round(f["sof_natija"] * 12, 0),
        "stockout_vs_yaroq_pct": round((out["yoqotish"]["Jami"]["stockout"]
                                        / out["yoqotish"]["Jami"]["yaroqsizlik"] - 1) * 100, 0),
    }
    return out


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(parents=True, exist_ok=True)
    kpi, abc, los, pl = load()
    chart_abc(abc)
    chart_losses(los[los["davr"] == "Oylik o'rtacha"].set_index("sinf"))
    chart_plans(pl)
    chart_monthly(los)
    nums = numbers(kpi, abc, los, pl)
    (BUILD / "numbers.json").write_text(json.dumps(nums, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
    # Hujjatlardagi asosiy da'volar raqamlarga mos kelishini tekshirish
    x = nums["xulosa"]
    assert x["moliya_qoplash_oy"] == 12.6 and x["farq_qoplash_oy"] == 2.1, x
    assert nums["reja"]["Muqobil reja"]["Jami"]["sof_natija"] > 0 > \
           nums["reja"]["Moliya rejasi"]["Jami"]["sof_natija"]
    print("Grafiklar:", sorted(p.name for p in FIG.glob("*.png")))
    print("Raqamlar:", BUILD / "numbers.json", "| xulosa:", x)
