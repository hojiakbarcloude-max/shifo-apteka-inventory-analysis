"""
Bosqich 0 — "Shifo Apteka" namunaviy datasetini yaratish.

Natija: data/raw/sotuvlar.csv  (15 dorixona x 60 SKU x 12 oy = 10 800 qator)

MUHIM — namuna va tarmoq farqi:
  Texnik topshiriqdagi pul qiymatlari (oylik daromad 42 mlrd, zaxira 18,6 mlrd)
  butun TARMOQ (120 dorixona) uchun. Datasetda esa faqat 15 dorixona bor.
  15 dorixona tarmoqning 15/120 = 1/8 qismi deb olinadi, shuning uchun namunadagi
  so'm qiymatlari tarmoq qiymatining 1/8 qismiga kalibrlanadi:
      namuna oylik daromadi = 42 000 000 000 / 8 = 5 250 000 000 so'm
      namuna zaxirasi        = 18 600 000 000 / 8 = 2 325 000 000 so'm
  Tarmoq bo'yicha pul qiymatini olish uchun namuna summasi NETWORK_SCALE (=8) ga
  ko'paytiriladi. Foizli ko'rsatkichlar (ulush, stock-out, yaroqsizlik darajasi)
  masshtabga bog'liq emas va o'zgarmaydi.
  Taxmin: namunadagi 15 dorixonaning o'rtacha hajmi tarmoq o'rtachasiga teng.

Ishga tushirish:  python python/generate_data.py   (loyiha ildizidan)
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42  # bir xil seed -> bir xil dataset
ROOT = Path(__file__).resolve().parents[1]
OUT_FILE = ROOT / "data" / "raw" / "sotuvlar.csv"

# --- Texnik topshiriq, 2-jadval (tarmoq, oylik) ---
NETWORK_PHARMACIES = 120
SAMPLE_PHARMACIES = 15
NETWORK_SCALE = NETWORK_PHARMACIES / SAMPLE_PHARMACIES  # = 8
NETWORK_MONTHLY_REVENUE = 42_000_000_000
NETWORK_STOCK = 18_600_000_000
MONTHS = pd.date_range("2025-01-01", periods=12, freq="MS")
DAYS_IN_MONTH = 30  # TZ dagi days of cover formulasi ham 30 kun bilan ishlaydi

# --- Texnik topshiriq, 1-jadval (tarmoq, oylik) ---
CLASSES = {
    #     SKU, daromad ulushi, zaxira qiymati,  stock-out, yaroqsizlik
    "A": (12, 0.76, 6_200_000_000, 0.18, 0.004),
    "B": (18, 0.18, 5_400_000_000, 0.09, 0.016),
    "C": (30, 0.06, 7_000_000_000, 0.04, 0.062),
}
SHARE_TOLERANCE = 0.03  # TZ: sinf ulushlari 1-jadvalga +-3 foizlik punkt mos kelsin


def sku_revenue_shares() -> dict[str, np.ndarray]:
    """Har bir SKU ning yillik daromaddagi ulushi (sinf ichida kamayish tartibida).

    Agar sinf ulushlari aynan 76/18/6 bo'lsa, 80% chegara bilan qilingan ABC
    13-SKU ni ham A ga qo'shib yuboradi (76% + ~1% < 80%). Shuning uchun ulushlar
    TZ ruxsat bergan +-3 p.p. ichida tanlangan va chegaralar atrofida zaxira
    (margin) qoldirilgan:
        A: 12 SKU = 77,5%  -> 12-SKU dan keyin kumulyativ 77,5%  (< 80%)
        B: 1-SKU = 3,0%    -> 13-SKU dan keyin 80,5%             (> 80% => B)
           18 SKU = 17,2%  -> 30-SKU dan keyin 94,7%             (< 95%)
        C: 1-SKU = 0,45%   -> 31-SKU dan keyin 95,15%            (> 95% => C)
    """
    def geometric(first, last, n):
        return np.geomspace(first, last, n)

    a = geometric(12.0, 3.4, 12)
    a = a / a.sum() * 77.5
    b_rest = geometric(1.4, 0.5, 17)
    b_rest = b_rest / b_rest.sum() * (17.2 - 3.0)
    b = np.concatenate([[3.0], b_rest])
    # C ning eng kattasi (0,45%) B ning eng kichigidan (~0,49%) kichik bo'lishi shart
    c_rest = geometric(0.40, 0.04, 29)
    c_rest = c_rest / c_rest.sum() * (100 - 77.5 - 17.2 - 0.45)
    c = np.concatenate([[0.45], c_rest])
    return {"A": a / 100, "B": b / 100, "C": c / 100}


def build_dataset(seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    # Dorixona hajmi: 1x dan 3x gacha, eng katta / eng kichik = 3 (TZ talabi)
    sizes = rng.permutation(np.linspace(1.0, 3.0, SAMPLE_PHARMACIES))
    pharmacy_weight = sizes / sizes.sum()
    pharmacy_ids = [f"D{i:02d}" for i in range(1, SAMPLE_PHARMACIES + 1)]

    # SKU lar: id lar aralashtiriladi, sinfi id raqamidan bilinmasin
    shares = sku_revenue_shares()
    sku_numbers = rng.permutation(np.arange(1, 61))
    skus, k = [], 0
    for cls, cls_shares in shares.items():
        stock_total = CLASSES[cls][2]
        # Sinf ichida zaxira daromadga to'liq proporsional emas (sqrt) — sekin
        # sotiladigan SKU ham javonda ma'lum minimum zaxira talab qiladi.
        stock_w = np.sqrt(cls_shares) / np.sqrt(cls_shares).sum()
        for s, sw in zip(cls_shares, stock_w):
            skus.append((f"SKU{sku_numbers[k]:03d}", cls, s, stock_total * sw))
            k += 1

    # Yengil mavsumiylik (qishda dori ko'proq sotiladi), o'rtachasi ~1
    season = 1 + 0.06 * np.cos(2 * np.pi * np.arange(12) / 12)
    season = season / season.mean()

    rows = []
    for p_id, p_w in zip(pharmacy_ids, pharmacy_weight):
        for sku_id, cls, rev_share, sku_stock in skus:
            stockout_rate, expiry_rate = CLASSES[cls][3], CLASSES[cls][4]
            for m, month in enumerate(MONTHS):
                revenue = rev_share * p_w * season[m] * rng.lognormal(0, 0.10)
                stock = sku_stock * p_w * rng.lognormal(0, 0.08)
                # stock-out kunlari: har kuni p ehtimol bilan tugab qolish
                stockout_days = rng.binomial(DAYS_IN_MONTH, stockout_rate)
                expiry = stock * expiry_rate * rng.lognormal(0, 0.15)
                rows.append((p_id, sku_id, cls, month.date(), revenue, stock,
                             stockout_days, expiry))

    df = pd.DataFrame(rows, columns=[
        "dorixona_id", "sku_id", "sinf", "oy", "daromad", "zaxira_qiymati",
        "stockout_kunlari", "yaroqsizlik_summasi"])
    return calibrate(df)


def calibrate(df: pd.DataFrame) -> pd.DataFrame:
    """Tasodifiy shovqindan keyin jami summalarni namuna maqsadiga aniq tenglash.

    Daromad: jami yillik = 42 mlrd / 8 * 12. Zaxira: har sinfning oylik o'rtachasi
    = 1-jadval / 8. Yaroqsizlik zaxira bilan bir xil koeffitsientda o'zgaradi
    (yaroqsizlik darajasi saqlanadi).
    """
    df = df.copy()
    target_rev = NETWORK_MONTHLY_REVENUE / NETWORK_SCALE * len(MONTHS)
    df["daromad"] *= target_rev / df["daromad"].sum()
    for cls, (_, _, stock_total, _, expiry_rate) in CLASSES.items():
        m = df["sinf"] == cls
        target_stock = stock_total / NETWORK_SCALE * len(MONTHS)
        k = target_stock / df.loc[m, "zaxira_qiymati"].sum()
        df.loc[m, "zaxira_qiymati"] *= k
        df.loc[m, "yaroqsizlik_summasi"] *= k
    for col in ["daromad", "zaxira_qiymati", "yaroqsizlik_summasi"]:
        df[col] = df[col].round().astype("int64")  # so'm — butun son
    return df


def abc_classes(df: pd.DataFrame) -> pd.Series:
    """ABC: SKU yillik daromadi bo'yicha, kumulyativ 80% / 95% chegaralari."""
    rev = df.groupby("sku_id")["daromad"].sum().sort_values(ascending=False)
    cum_pct = rev.cumsum() / rev.sum()
    return pd.Series(np.select([cum_pct <= 0.80, cum_pct <= 0.95], ["A", "B"], "C"),
                     index=rev.index)


def validate(df: pd.DataFrame) -> None:
    """TZ talablarini tekshiradi; birortasi buzilsa AssertionError."""
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    check("10 800 qator", len(df) == 10_800, len(df))
    check("15 dorixona", df["dorixona_id"].nunique() == 15, df["dorixona_id"].nunique())
    check("60 SKU", df["sku_id"].nunique() == 60, df["sku_id"].nunique())
    check("12 oy", df["oy"].nunique() == 12, df["oy"].nunique())
    check("Null yo'q", df.isna().sum().sum() == 0, int(df.isna().sum().sum()))
    check("Kombinatsiya takrorlanmaydi",
          not df.duplicated(["dorixona_id", "sku_id", "oy"]).any())
    num = ["daromad", "zaxira_qiymati", "stockout_kunlari", "yaroqsizlik_summasi"]
    check("Manfiy qiymat yo'q", (df[num] >= 0).all().all())
    check("Stock-out kunlari 0..30",
          df["stockout_kunlari"].between(0, DAYS_IN_MONTH).all())

    sku_cls = df.groupby("sku_id")["sinf"].nunique()
    check("Har SKU bitta sinfda", (sku_cls == 1).all())
    counts = df.drop_duplicates("sku_id")["sinf"].value_counts().to_dict()
    check("SKU soni A/B/C = 12/18/30",
          counts == {"A": 12, "B": 18, "C": 30}, counts)

    # Daromad / zaxira: namuna x 8 = tarmoq (TZ 2-jadval)
    monthly_rev = df["daromad"].sum() / 12
    stock = df["zaxira_qiymati"].sum() / 12
    check("Tarmoq oylik daromadi = 42 mlrd",
          abs(monthly_rev * NETWORK_SCALE - NETWORK_MONTHLY_REVENUE) < 1e6,
          f"{monthly_rev * NETWORK_SCALE:,.0f}")
    check("Tarmoq zaxirasi = 18,6 mlrd",
          abs(stock * NETWORK_SCALE - NETWORK_STOCK) < 1e6,
          f"{stock * NETWORK_SCALE:,.0f}")

    size = df.groupby("dorixona_id")["daromad"].sum()
    ratio = size.max() / size.min()
    check("Eng katta / eng kichik dorixona ~ 3x", 2.7 <= ratio <= 3.3, f"{ratio:.2f}")

    total_rev = df["daromad"].sum()
    for cls, (n, share, stock_total, so, ex) in CLASSES.items():
        d = df[df["sinf"] == cls]
        rev_share = d["daromad"].sum() / total_rev
        so_rate = d["stockout_kunlari"].sum() / (len(d) * DAYS_IN_MONTH)
        ex_rate = d["yaroqsizlik_summasi"].sum() / d["zaxira_qiymati"].sum()
        check(f"{cls}: daromad ulushi {share:.0%} +-3pp",
              abs(rev_share - share) <= SHARE_TOLERANCE, f"{rev_share:.2%}")
        check(f"{cls}: stock-out {so:.0%} +-1pp", abs(so_rate - so) <= 0.01, f"{so_rate:.2%}")
        check(f"{cls}: yaroqsizlik {ex:.1%} +-0.2pp", abs(ex_rate - ex) <= 0.002,
              f"{ex_rate:.2%}")

    abc = abc_classes(df)
    given = df.drop_duplicates("sku_id").set_index("sku_id")["sinf"]
    check("80/95 ABC natijasi 'sinf' ustuniga mos", (abc == given[abc.index]).all(),
          abc.value_counts().to_dict())

    width = max(len(c[0]) for c in checks)
    for name, ok, detail in checks:
        print(f"  [{'OK ' if ok else 'XATO'}] {name:<{width}}  {detail}")
    failed = [c[0] for c in checks if not c[1]]
    assert not failed, f"Validatsiya o'tmadi: {failed}"
    print(f"\nBarcha {len(checks)} ta tekshiruv o'tdi.")


def summary(df: pd.DataFrame) -> None:
    """Namuna va tarmoq ko'rsatkichlarini yonma-yon chop etadi."""
    g = df.groupby("sinf").agg(sku=("sku_id", "nunique"), daromad=("daromad", "sum"),
                               zaxira=("zaxira_qiymati", "sum"),
                               so_kun=("stockout_kunlari", "sum"), n=("sku_id", "size"),
                               yaroq=("yaroqsizlik_summasi", "sum"))
    out = pd.DataFrame({
        "SKU": g["sku"],
        "Daromad ulushi %": (g["daromad"] / g["daromad"].sum() * 100).round(1),
        "Zaxira ulushi %": (g["zaxira"] / g["zaxira"].sum() * 100).round(1),
        "Stock-out %": (g["so_kun"] / (g["n"] * DAYS_IN_MONTH) * 100).round(1),
        "Yaroqsizlik %": (g["yaroq"] / g["zaxira"] * 100).round(2),
        "Namuna oylik daromad, mln": (g["daromad"] / 12 / 1e6).round(0),
        "Namuna zaxira, mln": (g["zaxira"] / 12 / 1e6).round(0),
        "Tarmoq (x8) zaxira, mln": (g["zaxira"] / 12 * NETWORK_SCALE / 1e6).round(0),
    })
    print(out.to_string())


if __name__ == "__main__":
    data = build_dataset()
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUT_FILE, index=False, encoding="utf-8")
    print(f"Saqlandi: {OUT_FILE}  ({len(data):,} qator)\n")
    validate(data)
    print()
    summary(data)
