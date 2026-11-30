"""
"Shifo Apteka" — Bosqich 2+: Python tahlili.

Kiradi : SQL Server view'lari (Bosqich 1, sql/shifo_apteka.sql)
           v_sinf_oylik, v_sku_yillik, v_dorixona_yillik
Chiqadi: data/results/kpi_natijalar.csv      (2-vazifa)
         data/results/abc_natijalar.csv      (3-vazifa, SKU darajasida)
         data/results/abc_sinf_xulosa.csv    (3-vazifa, sinf darajasida)

Ma'lumot manbasi (TZ: "qaysi yo'lni tanlaganingizni kodda izohlang"):
  Asosiy yo'l — pd.read_sql() bilan SQL Server view'laridan o'qish (pyodbc).
  sotuvlar.csv bu yerda HECH QACHON ochilmaydi: aks holda SQL bosqichi
  behuda bo'ladi va zanjir uziladi.
  Har muvaffaqiyatli o'qishdan keyin view natijasi data/processed/ ga snapshot
  sifatida saqlanadi. SQL Server yo'q kompyuterda (masalan, GitHub'dan olingan
  nusxada) skript shu snapshotlardan o'qiydi — bu TZ ruxsat bergan
  "view natijasini CSV qilib eksport qilish" yo'li.

Masshtab: namunada 15 dorixona, tarmoqda 120 ta. Foizli KPI lar masshtabga
bog'liq emas. So'mdagi qiymatlar namuna uchun; tarmoq qiymati = namuna x 8.

Ishga tushirish:  python python/shifo_apteka_analysis.py   (loyiha ildizidan)
"""
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "data" / "results"

SQL_CONN = ("DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;"
            "DATABASE=ShifoApteka;Trusted_Connection=yes;")
NETWORK_SCALE = 120 / 15   # namuna -> tarmoq
DAYS_IN_MONTH = 30         # TZ: days of cover = zaxira / (oylik daromad / 30)
ABC_LIMITS = (0.80, 0.95)  # TZ: A <= 80%, B <= 95%, qolgani C

# TZ dagi tayyor bog'liqlik qoidalari
LOST_SALES_FACTOR = 0.55   # har 1% stock-out -> sinf daromadining 0,55% i yo'qoladi
GROSS_MARGIN = 0.22        # yalpi marja
STOCKOUT_PP_PER_10PCT = 4  # zaxira 10% ga kamaysa stock-out +4 p.p. (oshsa -4 p.p.)

# 5-vazifa: zaxira o'zgarishi (ulush), sinf bo'yicha
PLANS = {
    "Hozirgi holat": {"A": 0.00, "B": 0.00, "C": 0.00},
    "Moliya rejasi": {"A": -0.20, "B": -0.20, "C": -0.20},
    "Muqobil reja": {"A": +0.25, "B": 0.00, "C": -0.50},
}


# ============================================================================
# Ma'lumotni SQL'dan o'qish
# ============================================================================
def load_views(views=("v_sinf_oylik", "v_sku_yillik", "v_dorixona_yillik")) -> dict:
    """View'larni SQL Server'dan o'qiydi; ulanish bo'lmasa snapshotlardan."""
    PROCESSED.mkdir(parents=True, exist_ok=True)
    try:
        import pyodbc
        with pyodbc.connect(SQL_CONN, timeout=5) as cn:
            with warnings.catch_warnings():
                # pandas SQLAlchemy'ni tavsiya qiladi; pyodbc ham to'g'ri ishlaydi
                warnings.simplefilter("ignore", UserWarning)
                data = {v: pd.read_sql(f"SELECT * FROM dbo.{v}", cn) for v in views}
        for v, df in data.items():
            df.to_csv(PROCESSED / f"{v}.csv", index=False)
        print("Manba: SQL Server (pd.read_sql), snapshotlar data/processed/ da yangilandi")
    except Exception as e:  # pyodbc yo'q yoki server ishlamayapti
        missing = [v for v in views if not (PROCESSED / f"{v}.csv").exists()]
        if missing:
            raise RuntimeError(f"SQL Server'ga ulanib bo'lmadi ({e}) va "
                               f"snapshot yo'q: {missing}") from e
        data = {v: pd.read_csv(PROCESSED / f"{v}.csv") for v in views}
        print(f"Manba: data/processed/ snapshotlari (SQL ulanmadi: {type(e).__name__})")

    data["v_sinf_oylik"]["oy"] = pd.to_datetime(data["v_sinf_oylik"]["oy"])
    return data


def to_kpi_base(df: pd.DataFrame, by: str, months: int) -> pd.DataFrame:
    """Har qanday view'ni KPI funksiyalari kutadigan bir xil shaklga keltiradi.

    Natija ustunlari (bir qator = bir guruh, 12 oylik davr):
      yillik_daromad, ortacha_zaxira (oylik o'rtacha), stockout_kunlari,
      jami_kunlar, yillik_yaroqsizlik, oylar
    """
    return pd.DataFrame({
        "yillik_daromad": df["yillik_daromad"],
        "ortacha_zaxira": df["ortacha_zaxira"],
        "stockout_kunlari": df["stockout_kunlari"],
        "jami_kunlar": df["jami_kunlar"],
        "yillik_yaroqsizlik": df["yillik_yaroqsizlik"],
        "oylar": months,
    }).set_axis(df[by].values).rename_axis(by)


def sinf_base(v_sinf_oylik: pd.DataFrame) -> pd.DataFrame:
    """v_sinf_oylik (sinf x oy) -> sinf bo'yicha yillik baza."""
    months = v_sinf_oylik["oy"].nunique()
    g = v_sinf_oylik.groupby("sinf").agg(
        yillik_daromad=("daromad", "sum"),
        zaxira_sum=("zaxira_qiymati", "sum"),
        stockout_kunlari=("stockout_kunlari", "sum"),
        qator_soni=("qator_soni", "sum"),
        yillik_yaroqsizlik=("yaroqsizlik_summasi", "sum"),
    ).reset_index()
    g["ortacha_zaxira"] = g["zaxira_sum"] / months           # oy oxiri qoldiqlari o'rtachasi
    g["jami_kunlar"] = g["qator_soni"] * DAYS_IN_MONTH
    return to_kpi_base(g, "sinf", months)


# ============================================================================
# 2-vazifa — beshta KPI (har biri alohida funksiya; DataFrame -> Series)
# Kirish: to_kpi_base() shaklidagi DataFrame. Har qator uchun natija qaytadi.
# ============================================================================
def stockout_darajasi(df: pd.DataFrame) -> pd.Series:
    """Stock-out darajasi, % = stock-out kunlari / jami kunlar x 100."""
    return df["stockout_kunlari"] / df["jami_kunlar"] * 100


def xizmat_darajasi(df: pd.DataFrame) -> pd.Series:
    """Xizmat darajasi, % = 100 - stock-out darajasi."""
    return 100 - stockout_darajasi(df)


def yaroqsizlik_darajasi(df: pd.DataFrame) -> pd.Series:
    """Yordamchi: oylik yaroqsizlik darajasi, % = oylik yaroqsizlik / o'rtacha zaxira."""
    return df["yillik_yaroqsizlik"] / df["oylar"] / df["ortacha_zaxira"] * 100


def yaroqsizlik_yoqotishi(df: pd.DataFrame) -> pd.Series:
    """Oylik yaroqsizlik yo'qotishi, so'm = zaxira qiymati x yaroqsizlik darajasi."""
    return df["ortacha_zaxira"] * yaroqsizlik_darajasi(df) / 100


def zaxira_aylanmasi(df: pd.DataFrame) -> pd.Series:
    """Zaxira aylanmasi, marta/yil = yillik daromad / o'rtacha zaxira.
    (TZ formulasi daromad bo'yicha; tannarx bo'yicha emas.)"""
    return df["yillik_daromad"] / df["ortacha_zaxira"]


def days_of_cover(df: pd.DataFrame) -> pd.Series:
    """Days of cover, kun = zaxira qiymati / (oylik daromad / 30)."""
    oylik_daromad = df["yillik_daromad"] / df["oylar"]
    return df["ortacha_zaxira"] / (oylik_daromad / DAYS_IN_MONTH)


def kpi_table(base: pd.DataFrame, kesim: str) -> pd.DataFrame:
    """Beshta KPI ni bitta kesim uchun jadvalga yig'adi."""
    out = pd.DataFrame({
        "kesim": kesim,
        "guruh": base.index.astype(str),
        "yillik_daromad": base["yillik_daromad"].values,
        "ortacha_zaxira": base["ortacha_zaxira"].values,
        "stockout_darajasi_pct": stockout_darajasi(base).values,
        "xizmat_darajasi_pct": xizmat_darajasi(base).values,
        "yaroqsizlik_darajasi_pct": yaroqsizlik_darajasi(base).values,
        "yaroqsizlik_yoqotishi_oylik": yaroqsizlik_yoqotishi(base).values,
        "zaxira_aylanmasi": zaxira_aylanmasi(base).values,
        "days_of_cover": days_of_cover(base).values,
    })
    # Tarmoq (120 dorixona) qiymati faqat umumiy va sinf kesimida ma'noli;
    # bitta dorixonani 8 ga ko'paytirish ma'nosiz.
    scale = NETWORK_SCALE if kesim in ("umumiy", "sinf") else np.nan
    out["tarmoq_oylik_daromad"] = out["yillik_daromad"] / 12 * scale
    out["tarmoq_ortacha_zaxira"] = out["ortacha_zaxira"] * scale
    out["tarmoq_yaroqsizlik_oylik"] = out["yaroqsizlik_yoqotishi_oylik"] * scale
    return out


def run_kpi(views: dict) -> pd.DataFrame:
    sinf = sinf_base(views["v_sinf_oylik"])
    umumiy = sinf.sum().to_frame("Tarmoq namunasi").T.rename_axis("guruh")
    umumiy["oylar"] = sinf["oylar"].iloc[0]  # oylar yig'ilmaydi
    dorixona = to_kpi_base(views["v_dorixona_yillik"], "dorixona_id", months=12)

    kpi = pd.concat([kpi_table(umumiy, "umumiy"),
                     kpi_table(sinf, "sinf"),
                     kpi_table(dorixona, "dorixona").sort_values(
                         "yillik_daromad", ascending=False)],
                    ignore_index=True)
    kpi.to_csv(RESULTS / "kpi_natijalar.csv", index=False)
    return kpi


# ============================================================================
# 3-vazifa — ABC tahlili (v_sku_yillik)
# ============================================================================
def abc_analysis(v_sku_yillik: pd.DataFrame) -> pd.DataFrame:
    """SKU larni yillik daromad bo'yicha tartiblab ABC sinfini beradi.

    Qoida: kumulyativ ulush (shu SKU ni ham qo'shgandan keyin) <= 80% -> A,
    <= 95% -> B, qolgani -> C.
    """
    df = v_sku_yillik.sort_values("yillik_daromad", ascending=False).reset_index(drop=True)
    df = df.rename(columns={"sinf": "berilgan_sinf"})
    df.insert(0, "reyting", np.arange(1, len(df) + 1))
    df["daromad_ulushi_pct"] = df["yillik_daromad"] / df["yillik_daromad"].sum() * 100
    df["zaxira_ulushi_pct"] = df["ortacha_zaxira"] / df["ortacha_zaxira"].sum() * 100
    df["kumulyativ_daromad"] = df["yillik_daromad"].cumsum()
    df["kumulyativ_pct"] = df["kumulyativ_daromad"] / df["yillik_daromad"].sum() * 100
    a, b = (x * 100 for x in ABC_LIMITS)
    df["abc_sinf"] = np.select([df["kumulyativ_pct"] <= a, df["kumulyativ_pct"] <= b],
                               ["A", "B"], "C")
    df["mos"] = df["abc_sinf"] == df["berilgan_sinf"]
    return df


def abc_summary(abc: pd.DataFrame) -> pd.DataFrame:
    """Sinf bo'yicha jadval: SKU soni/ulushi, daromad/zaxira ulushi, stock-out, yaroqsizlik."""
    g = abc.groupby("abc_sinf").agg(
        sku_soni=("sku_id", "count"),
        yillik_daromad=("yillik_daromad", "sum"),
        ortacha_zaxira=("ortacha_zaxira", "sum"),
        stockout_kunlari=("stockout_kunlari", "sum"),
        jami_kunlar=("jami_kunlar", "sum"),
        yillik_yaroqsizlik=("yillik_yaroqsizlik", "sum"),
    )
    g["oylar"] = 12
    out = pd.DataFrame({
        "sku_soni": g["sku_soni"],
        "sku_ulushi_pct": g["sku_soni"] / g["sku_soni"].sum() * 100,
        "daromad_ulushi_pct": g["yillik_daromad"] / g["yillik_daromad"].sum() * 100,
        "zaxira_ulushi_pct": g["ortacha_zaxira"] / g["ortacha_zaxira"].sum() * 100,
        "stockout_darajasi_pct": stockout_darajasi(g),
        "yaroqsizlik_darajasi_pct": yaroqsizlik_darajasi(g),
        "days_of_cover": days_of_cover(g),
    })
    # >1: sinf daromadiga nisbatan ortiqcha zaxira ushlaydi; <1: kam zaxira ushlaydi
    out["zaxira_daromad_nisbati"] = out["zaxira_ulushi_pct"] / out["daromad_ulushi_pct"]
    return out.rename_axis("sinf").reset_index()


def run_abc(views: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    abc = abc_analysis(views["v_sku_yillik"])
    summary = abc_summary(abc)
    abc.to_csv(RESULTS / "abc_natijalar.csv", index=False)
    summary.to_csv(RESULTS / "abc_sinf_xulosa.csv", index=False)
    return abc, summary


# ============================================================================
# 4-vazifa — ikki yo'qotishni pulga aylantirish (v_sinf_oylik + KPI funksiyalari)
# ============================================================================
def yoqotilgan_yalpi_foyda(daromad, stockout_rate):
    """Stock-out tufayli yo'qotilgan yalpi foyda (so'm).

    stockout_rate — ULUSH (18% = 0.18), foiz emas.
    Yo'qotilgan sotuv = daromad x stock-out x 0,55;  yalpi foyda = sotuv x 22%.
    """
    yoqotilgan_sotuv = daromad * stockout_rate * LOST_SALES_FACTOR
    return yoqotilgan_sotuv * GROSS_MARGIN


def monthly_losses(v_sinf_oylik: pd.DataFrame) -> pd.DataFrame:
    """Sinf x oy darajasida ikki yo'qotish (namuna, so'm).

    Stock-out darajasi va yaroqsizlik 2-vazifadagi KPI funksiyalari bilan
    har bir sinf-oy qatori uchun hisoblanadi.
    """
    base = pd.DataFrame({
        "yillik_daromad": v_sinf_oylik["daromad"],    # 1 oylik qator: "yillik" = shu oy
        "ortacha_zaxira": v_sinf_oylik["zaxira_qiymati"],
        "stockout_kunlari": v_sinf_oylik["stockout_kunlari"],
        "jami_kunlar": v_sinf_oylik["qator_soni"] * DAYS_IN_MONTH,
        "yillik_yaroqsizlik": v_sinf_oylik["yaroqsizlik_summasi"],
        "oylar": 1,
    })
    out = v_sinf_oylik[["sinf", "oy", "daromad", "zaxira_qiymati"]].copy()
    out["stockout_darajasi_pct"] = stockout_darajasi(base)
    out["yaroqsizlik_yoqotishi"] = yaroqsizlik_yoqotishi(base)
    out["yoqotilgan_sotuv"] = (out["daromad"] * out["stockout_darajasi_pct"] / 100
                               * LOST_SALES_FACTOR)
    out["yoqotilgan_yalpi_foyda"] = yoqotilgan_yalpi_foyda(
        out["daromad"], out["stockout_darajasi_pct"] / 100)
    return out.sort_values(["oy", "sinf"]).reset_index(drop=True)


def losses_table(monthly: pd.DataFrame) -> pd.DataFrame:
    """yoqotishlar.csv: oylik (sinf + Jami), yillik va oylik o'rtacha qatorlar."""
    money = ["daromad", "zaxira_qiymati", "yaroqsizlik_yoqotishi",
             "yoqotilgan_sotuv", "yoqotilgan_yalpi_foyda"]
    m = monthly.copy()
    m["davr"] = m["oy"].dt.strftime("%Y-%m")
    jami_oy = m.groupby(["davr", "oy"], as_index=False)[money].sum().assign(sinf="Jami")
    oylik = pd.concat([m, jami_oy], ignore_index=True)

    yillik = oylik.groupby("sinf", as_index=False)[money].sum().assign(davr="Yillik")
    yillik["zaxira_qiymati"] /= 12  # zaxira — qoldiq, yig'ilmaydi: o'rtacha olinadi
    ortacha = yillik.copy().assign(davr="Oylik o'rtacha")
    for c in money:
        if c != "zaxira_qiymati":
            ortacha[c] = yillik[c] / 12

    t = pd.concat([oylik, yillik, ortacha], ignore_index=True)
    # stock-out darajasi agregat qatorlarda daromad bilan tortilgan holda qayta tiklanadi
    t["stockout_darajasi_pct"] = (t["yoqotilgan_sotuv"] / t["daromad"]
                                  / LOST_SALES_FACTOR * 100)
    t["jami_yoqotish"] = t["yaroqsizlik_yoqotishi"] + t["yoqotilgan_yalpi_foyda"]
    t["katta_yoqotish"] = np.where(t["yoqotilgan_yalpi_foyda"] > t["yaroqsizlik_yoqotishi"],
                                   "Stock-out", "Yaroqsizlik")
    for c in ["yaroqsizlik_yoqotishi", "yoqotilgan_yalpi_foyda", "jami_yoqotish"]:
        t["tarmoq_" + c] = t[c] * NETWORK_SCALE
    cols = ["davr", "sinf", "daromad", "zaxira_qiymati", "stockout_darajasi_pct",
            "yaroqsizlik_yoqotishi", "yoqotilgan_sotuv", "yoqotilgan_yalpi_foyda",
            "jami_yoqotish", "katta_yoqotish", "tarmoq_yaroqsizlik_yoqotishi",
            "tarmoq_yoqotilgan_yalpi_foyda", "tarmoq_jami_yoqotish"]
    return t[cols]


def run_losses(views: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    monthly = monthly_losses(views["v_sinf_oylik"])
    table = losses_table(monthly)
    table.to_csv(RESULTS / "yoqotishlar.csv", index=False)
    return monthly, table


# ============================================================================
# 5-vazifa — ikki rejani hisoblash (4-vazifadagi oylik yo'qotishlar ustiga)
# ============================================================================
def new_stockout_rate(rate, zaxira_change):
    """Yangi stock-out darajasi (ulush). zaxira_change: -0.20 = 20% kamayish.

    TZ: zaxira 10% kamaysa +4 p.p.; oshsa -4 p.p. — chiziqli deb olinadi.
    0..1 oralig'ida cheklanadi; cheklangan bo'lsa flag True.
    """
    raw = rate - zaxira_change / 0.10 * STOCKOUT_PP_PER_10PCT / 100
    return np.clip(raw, 0, 1), (raw < 0) | (raw > 1)


def plan_scenario(monthly: pd.DataFrame, changes: dict) -> pd.DataFrame:
    """Bitta reja: har sinf-oy qatoriga zaxira o'zgarishini qo'llaydi.

    Taxminlar (TZ da berilmagan, eng sodda variant):
      * yaroqsizlik darajasi o'zgarmaydi -> yaroqsizlik summasi zaxira bilan
        bir xil foizda o'zgaradi;
      * yo'qotilgan foyda formulasi joriy sinf daromadiga qo'llanadi.
    """
    m = monthly.copy()
    ch = m["sinf"].map(changes)
    rate = m["stockout_darajasi_pct"] / 100
    m["yangi_zaxira"] = m["zaxira_qiymati"] * (1 + ch)
    m["yangi_stockout"], m["chegaralangan"] = new_stockout_rate(rate, ch)
    m["yangi_yaroqsizlik"] = m["yaroqsizlik_yoqotishi"] * (1 + ch)
    m["yangi_yalpi_foyda_yoqotish"] = yoqotilgan_yalpi_foyda(m["daromad"], m["yangi_stockout"])
    return m


def run_plans(monthly: pd.DataFrame) -> pd.DataFrame:
    """rejalar_taqqoslash.csv — barcha so'm qiymatlar TARMOQ (x8), oylik o'rtacha."""
    rows = []
    for plan, changes in PLANS.items():
        m = plan_scenario(monthly, changes)
        g = m.groupby("sinf").agg(
            daromad=("daromad", "sum"),
            zaxira=("zaxira_qiymati", "sum"), yangi_zaxira=("yangi_zaxira", "sum"),
            yaroqsizlik=("yangi_yaroqsizlik", "sum"),
            stockout_yoqotish=("yangi_yalpi_foyda_yoqotish", "sum"),
            chegaralangan_oylar=("chegaralangan", "sum"),
        )
        g["stockout_x_daromad"] = (m["yangi_stockout"] * m["daromad"]).groupby(m["sinf"]).sum()
        g.loc["Jami"] = g.sum()
        g = g / 12  # 12 oy -> oylik o'rtacha (zaxira ham oylik qoldiqlar o'rtachasi)
        for sinf, r in g.iterrows():
            rows.append({
                "reja": plan, "sinf": sinf,
                "zaxira_ozgarishi_pct": (r["yangi_zaxira"] / r["zaxira"] - 1) * 100,
                "zaxira_qiymati": r["yangi_zaxira"] * NETWORK_SCALE,
                "bosh_naqd_pul": (r["zaxira"] - r["yangi_zaxira"]) * NETWORK_SCALE,
                "stockout_darajasi_pct": r["stockout_x_daromad"] / r["daromad"] * 100,
                "oylik_yaroqsizlik_yoqotishi": r["yaroqsizlik"] * NETWORK_SCALE,
                "oylik_stockout_yoqotishi": r["stockout_yoqotish"] * NETWORK_SCALE,
                "chegaralangan_oylar": int(r["chegaralangan_oylar"] * 12),
            })
    t = pd.DataFrame(rows)
    t["oylik_jami_yoqotish"] = t["oylik_yaroqsizlik_yoqotishi"] + t["oylik_stockout_yoqotishi"]
    # Oylik sof natija: hozirgi holatga nisbatan yo'qotish qanchaga kamaydi (+ yaxshi)
    current = t[t["reja"] == "Hozirgi holat"].set_index("sinf")["oylik_jami_yoqotish"]
    t["oylik_sof_natija"] = t["sinf"].map(current) - t["oylik_jami_yoqotish"]
    # Bir martalik naqd pul necha oylik qo'shimcha zararga teng (faqat natija salbiy bo'lsa)
    worse = t["oylik_sof_natija"] < 0
    t["naqd_pul_qoplash_oylari"] = np.where(
        worse, t["bosh_naqd_pul"] / -t["oylik_sof_natija"].where(worse), np.nan)
    t["masshtab"] = "tarmoq: 120 dorixona (namuna x 8), oylik"
    t.to_csv(RESULTS / "rejalar_taqqoslash.csv", index=False)
    return t


def plans_pivot(plans: pd.DataFrame) -> pd.DataFrame:
    """TZ dagi 5c jadval shakli: ko'rsatkich x reja (Jami, mln so'm)."""
    j = plans[plans["sinf"] == "Jami"].set_index("reja")
    p = j[["zaxira_qiymati", "bosh_naqd_pul", "oylik_yaroqsizlik_yoqotishi",
           "oylik_stockout_yoqotishi", "oylik_jami_yoqotish", "oylik_sof_natija"]].T / 1e6
    return p.rename(index={
        "zaxira_qiymati": "Zaxira qiymati", "bosh_naqd_pul": "Bo'shaydigan naqd pul",
        "oylik_yaroqsizlik_yoqotishi": "Oylik yaroqsizlik yo'qotishi",
        "oylik_stockout_yoqotishi": "Oylik stock-out yo'qotishi",
        "oylik_jami_yoqotish": "Oylik jami yo'qotish",
        "oylik_sof_natija": "Oylik sof natija (hozirgiga nisbatan)"})


# ============================================================================
# O'z-o'zini tekshirish
# ============================================================================
def self_check(kpi, abc, summary, losses, plans) -> None:
    sinf = kpi[kpi["kesim"] == "sinf"]
    umumiy = kpi[kpi["kesim"] == "umumiy"].iloc[0]
    dorixona = kpi[kpi["kesim"] == "dorixona"]
    # uch kesim bir xil jamiga yig'iladi
    assert np.isclose(sinf["yillik_daromad"].sum(), umumiy["yillik_daromad"])
    assert np.isclose(dorixona["yillik_daromad"].sum(), umumiy["yillik_daromad"])
    assert np.allclose(kpi["xizmat_darajasi_pct"] + kpi["stockout_darajasi_pct"], 100)
    assert kpi["stockout_darajasi_pct"].between(0, 100).all()
    # tarmoq = 42 mlrd daromad, 18,6 mlrd zaxira (TZ 2-jadval)
    assert abs(umumiy["tarmoq_oylik_daromad"] - 42e9) < 1e6
    assert abs(umumiy["tarmoq_ortacha_zaxira"] - 18.6e9) < 1e6
    # ABC
    assert len(abc) == 60 and abc["kumulyativ_pct"].is_monotonic_increasing
    assert np.isclose(abc["kumulyativ_pct"].iloc[-1], 100)
    assert np.isclose(summary["daromad_ulushi_pct"].sum(), 100)
    assert np.isclose(summary["zaxira_ulushi_pct"].sum(), 100)

    # 4-vazifa: yillik = 12 oy yig'indisi; KPI dagi yaroqsizlik bilan bir xil
    y = losses.set_index(["davr", "sinf"])
    oylar = losses[losses["davr"].str.match(r"\d{4}-\d{2}")]
    assert np.isclose(oylar[oylar["sinf"] == "Jami"]["jami_yoqotish"].sum(),
                      y.loc[("Yillik", "Jami"), "jami_yoqotish"])
    assert np.isclose(y.loc[("Oylik o'rtacha", "Jami"), "tarmoq_yaroqsizlik_yoqotishi"],
                      umumiy["tarmoq_yaroqsizlik_oylik"])
    # stock-out ulush sifatida: 18% -> 0.18 (foiz bilan 100 barobar katta chiqardi)
    assert np.isclose(yoqotilgan_yalpi_foyda(100, 0.18), 100 * 0.18 * 0.55 * 0.22)

    # 5-vazifa: qoidaning o'zi va reja natijalari
    assert np.isclose(new_stockout_rate(0.18, -0.20)[0], 0.26)   # -20% -> +8 p.p.
    assert np.isclose(new_stockout_rate(0.18, +0.25)[0], 0.08)   # +25% -> -10 p.p.
    assert new_stockout_rate(0.05, +0.25)[0] == 0 and new_stockout_rate(0.05, +0.25)[1]
    p = plans.set_index(["reja", "sinf"])
    hozirgi = p.loc[("Hozirgi holat", "Jami")]
    assert np.isclose(hozirgi["oylik_jami_yoqotish"],
                      y.loc[("Oylik o'rtacha", "Jami"), "tarmoq_jami_yoqotish"])
    assert abs(p.loc[("Moliya rejasi", "Jami"), "bosh_naqd_pul"] - 0.20 * 18.6e9) < 1e6
    assert abs(p.loc[("Muqobil reja", "Jami"), "bosh_naqd_pul"]
               - (0.50 * 7.0e9 - 0.25 * 6.2e9)) < 1e6
    for sinf, pp in [("A", 8), ("B", 8), ("C", 8)]:
        d = (p.loc[("Moliya rejasi", sinf), "stockout_darajasi_pct"]
             - p.loc[("Hozirgi holat", sinf), "stockout_darajasi_pct"])
        assert np.isclose(d, pp), (sinf, d)
    print("O'z-o'zini tekshirish: OK")


def fmt_mln(x):
    return f"{x / 1e6:,.0f}"


if __name__ == "__main__":
    RESULTS.mkdir(parents=True, exist_ok=True)
    views = load_views()

    print("\n=== 2-vazifa: KPI ===")
    kpi = run_kpi(views)
    show = kpi[kpi["kesim"] != "dorixona"].copy()
    print(show[["kesim", "guruh", "stockout_darajasi_pct", "xizmat_darajasi_pct",
                "yaroqsizlik_darajasi_pct", "zaxira_aylanmasi", "days_of_cover"]]
          .round(2).to_string(index=False))
    print("\nTarmoq (x8), mln so'm:")
    print(show[["guruh", "tarmoq_oylik_daromad", "tarmoq_ortacha_zaxira",
                "tarmoq_yaroqsizlik_oylik"]].set_index("guruh").map(fmt_mln).to_string())
    d = kpi[kpi["kesim"] == "dorixona"]
    print(f"\nDorixonalar: days of cover {d['days_of_cover'].min():.1f}–"
          f"{d['days_of_cover'].max():.1f} kun, stock-out "
          f"{d['stockout_darajasi_pct'].min():.1f}–{d['stockout_darajasi_pct'].max():.1f}%")

    print("\n=== 3-vazifa: ABC ===")
    abc, summary = run_abc(views)
    print("Chegaradagi SKU lar:")
    print(abc.loc[[10, 11, 12, 13, 28, 29, 30, 31],
                  ["reyting", "sku_id", "daromad_ulushi_pct", "kumulyativ_pct",
                   "abc_sinf", "berilgan_sinf"]].round(2).to_string(index=False))
    print(f"\n1-jadval bilan mos: {abc['mos'].sum()}/60 SKU")
    print(summary.round(2).to_string(index=False))

    print("\n=== 4-vazifa: ikki yo'qotish (tarmoq, oylik o'rtacha, mln so'm) ===")
    monthly, losses = run_losses(views)
    o = losses[losses["davr"] == "Oylik o'rtacha"].set_index("sinf")
    print(pd.DataFrame({
        "Stock-out %": o["stockout_darajasi_pct"].round(1),
        "Yaroqsizlik": (o["tarmoq_yaroqsizlik_yoqotishi"] / 1e6).round(0),
        "Yo'qotilgan yalpi foyda": (o["tarmoq_yoqotilgan_yalpi_foyda"] / 1e6).round(0),
        "Jami": (o["tarmoq_jami_yoqotish"] / 1e6).round(0),
        "Kattarog'i": o["katta_yoqotish"],
    }).to_string())
    yj = losses.set_index(["davr", "sinf"]).loc[("Yillik", "Jami")]
    print(f"Yillik (tarmoq): yaroqsizlik {fmt_mln(yj['tarmoq_yaroqsizlik_yoqotishi'])}, "
          f"stock-out {fmt_mln(yj['tarmoq_yoqotilgan_yalpi_foyda'])} mln so'm")

    print("\n=== 5-vazifa: ikki reja (tarmoq, mln so'm) ===")
    plans = run_plans(monthly)
    print(plans_pivot(plans).round(0).to_string())
    print("\nSinf bo'yicha stock-out, %:")
    print(plans.pivot(index="sinf", columns="reja", values="stockout_darajasi_pct")
          .round(1).to_string())
    clipped = plans.loc[plans["sinf"] != "Jami", "chegaralangan_oylar"].sum()
    print(f"0–100% chegarasiga urilgan sinf-oylar: {clipped}")
    q = plans[(plans["sinf"] == "Jami") & plans["naqd_pul_qoplash_oylari"].notna()]
    for _, r in q.iterrows():
        print(f"{r['reja']}: bo'shagan naqd pul {r['naqd_pul_qoplash_oylari']:.1f} oyda "
              f"qo'shimcha yo'qotishga ketadi")

    print()
    self_check(kpi, abc, summary, losses, plans)
    print(f"\nSaqlandi: {RESULTS}")
