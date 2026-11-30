/* =====================================================================
   "Shifo Apteka" — Bosqich 1: SQL (SQL Server 2019+)
   Kiradi : data/raw/sotuvlar.csv  (Bosqich 0, Python)
   Chiqadi: dbo.sotuvlar jadvali + v_sinf_oylik + v_sku_yillik view'lari

   Ishga tushirish:
     SSMS  : faylni ochib F5. Avval quyidagi CSV yo'lini o'zingiznikiga moslang.
     sqlcmd: sqlcmd -S localhost -E -C -i sql\shifo_apteka.sql

   Eslatma: namunada 15 dorixona bor (tarmoq 120 ta). Bu yerdagi so'm summalari
   namuna summalari; tarmoq summasi = namuna x 8 (docs/project_documentation.md).
   ===================================================================== */

-- 0. Database --------------------------------------------------------------
IF DB_ID(N'ShifoApteka') IS NULL
    CREATE DATABASE ShifoApteka;
GO
USE ShifoApteka;
GO

-- 1a. Jadval -----------------------------------------------------------------
-- Skript qayta ishga tushirilsa natija bir xil bo'lishi uchun avval o'chiriladi.
DROP VIEW  IF EXISTS dbo.v_sinf_oylik;
DROP VIEW  IF EXISTS dbo.v_sku_yillik;
DROP VIEW  IF EXISTS dbo.v_dorixona_yillik;
DROP TABLE IF EXISTS dbo.sotuvlar;
GO

CREATE TABLE dbo.sotuvlar (
    dorixona_id         VARCHAR(10) NOT NULL,
    sku_id              VARCHAR(10) NOT NULL,
    sinf                CHAR(1)     NOT NULL CHECK (sinf IN ('A', 'B', 'C')),
    oy                  DATE        NOT NULL,           -- oyning 1-kuni
    daromad             BIGINT      NOT NULL CHECK (daromad >= 0),          -- so'm
    zaxira_qiymati      BIGINT      NOT NULL CHECK (zaxira_qiymati >= 0),   -- so'm, oy oxiri
    stockout_kunlari    TINYINT     NOT NULL CHECK (stockout_kunlari BETWEEN 0 AND 30),
    yaroqsizlik_summasi BIGINT      NOT NULL CHECK (yaroqsizlik_summasi >= 0), -- so'm
    CONSTRAINT PK_sotuvlar PRIMARY KEY (dorixona_id, sku_id, oy)  -- takror qator bo'lmaydi
);
GO

-- 1b. CSV dan yuklash ------------------------------------------------------
-- Yo'lni o'zingizning kompyuteringizdagi joyga moslang.
-- SQL Server xizmati (NT Service\MSSQLSERVER) bu faylni o'qiy olishi kerak.
BULK INSERT dbo.sotuvlar
FROM 'C:\Users\Asus\Desktop\CLOUDE_PRO\PROJECT_6\Shifo_Apteka\data\raw\sotuvlar.csv'
WITH (
    FORMAT          = 'CSV',
    FIRSTROW        = 2,       -- 1-qator sarlavha
    FIELDTERMINATOR = ',',
    ROWTERMINATOR   = '0x0a',
    CODEPAGE        = '65001', -- UTF-8
    TABLOCK
);
GO

-- Yuklash nazorati: 10 800 qator, 15 dorixona, 60 SKU, 12 oy kutiladi
SELECT COUNT(*)                    AS qatorlar,
       COUNT(DISTINCT dorixona_id) AS dorixonalar,
       COUNT(DISTINCT sku_id)      AS skular,
       COUNT(DISTINCT oy)          AS oylar
FROM dbo.sotuvlar;
GO

-- 1c. To'rtta so'rov -----------------------------------------------------

-- So'rov 1. Jami daromad (12 oy) va oylik o'rtacha
SELECT SUM(daromad)      AS jami_daromad,
       SUM(daromad) / 12 AS oylik_ortacha_daromad
FROM dbo.sotuvlar;

-- So'rov 2. Sinf bo'yicha daromad va zaxira (+ ulushlar — burilish nuqtasi shu yerda)
-- Zaxira — oy oxiridagi qoldiq, shuning uchun 12 oyga bo'linib o'rtacha olinadi.
SELECT sinf,
       COUNT(DISTINCT sku_id)                                         AS sku_soni,
       SUM(daromad)                                                   AS daromad,
       SUM(zaxira_qiymati) / 12                                       AS ortacha_zaxira,
       CAST(100.0 * SUM(daromad) / SUM(SUM(daromad)) OVER ()
            AS DECIMAL(5, 1))                                         AS daromad_ulushi_pct,
       CAST(100.0 * SUM(zaxira_qiymati) / SUM(SUM(zaxira_qiymati)) OVER ()
            AS DECIMAL(5, 1))                                         AS zaxira_ulushi_pct
FROM dbo.sotuvlar
GROUP BY sinf
ORDER BY sinf;

-- So'rov 3. Dorixona bo'yicha daromad, kattadan kichikka
SELECT dorixona_id,
       SUM(daromad)        AS daromad,
       SUM(zaxira_qiymati) / 12 AS ortacha_zaxira
FROM dbo.sotuvlar
GROUP BY dorixona_id
ORDER BY daromad DESC;

-- So'rov 4. Oylar bo'yicha daromad dinamikasi
SELECT oy,
       SUM(daromad)        AS daromad,
       SUM(zaxira_qiymati) AS zaxira_qiymati
FROM dbo.sotuvlar
GROUP BY oy
ORDER BY oy;
GO

-- 1d. Python uchun view'lar ------------------------------------------------

/* v_sinf_oylik — sinf x oy yig'indilari. 2, 4, 5-vazifalar shundan o'qiydi.
   qator_soni — TZ dagi ustunlarga qo'shimcha: stock-out darajasining maxraji
   (jami kunlar = qator_soni x 30) uchun kerak. */
CREATE VIEW dbo.v_sinf_oylik AS
SELECT sinf,
       oy,
       SUM(daromad)                                AS daromad,
       SUM(zaxira_qiymati)                         AS zaxira_qiymati,
       SUM(CAST(stockout_kunlari AS INT))          AS stockout_kunlari,
       SUM(yaroqsizlik_summasi)                    AS yaroqsizlik_summasi,
       COUNT(*)                                    AS qator_soni
FROM dbo.sotuvlar
GROUP BY sinf, oy;
GO

/* v_sku_yillik — SKU bo'yicha yillik ko'rsatkichlar. 3-vazifa (ABC) shundan o'qiydi.
   ortacha_zaxira = SKU ning oylik jami zaxirasi o'rtachasi (SUM / oylar soni),
   ya'ni bir oyda tarmoq-namunasida shu SKU dan qancha zaxira turgani.
   Oxirgi 3 ustun TZ ga qo'shimcha: ABC sinflari bo'yicha stock-out va
   yaroqsizlik darajasini hisoblash uchun. */
CREATE VIEW dbo.v_sku_yillik AS
SELECT sku_id,
       sinf,
       SUM(daromad)                                          AS yillik_daromad,
       SUM(zaxira_qiymati) / COUNT(DISTINCT oy)              AS ortacha_zaxira,
       SUM(CAST(stockout_kunlari AS INT))                    AS stockout_kunlari,
       COUNT(*) * 30                                         AS jami_kunlar,
       SUM(yaroqsizlik_summasi)                              AS yillik_yaroqsizlik
FROM dbo.sotuvlar
GROUP BY sku_id, sinf;
GO

/* v_dorixona_yillik — QO'SHIMCHA view (TZ da ikkita view so'ralgan).
   Sabab: 2-vazifa KPI larni dorixona kesimida ham talab qiladi, lekin
   v_sinf_oylik da dorixona ustuni yo'q. Python CSV ni qayta ochmasligi uchun
   dorixona ma'lumoti ham SQL view orqali beriladi. */
CREATE VIEW dbo.v_dorixona_yillik AS
SELECT dorixona_id,
       SUM(daromad)                                AS yillik_daromad,
       SUM(zaxira_qiymati) / COUNT(DISTINCT oy)    AS ortacha_zaxira,
       SUM(CAST(stockout_kunlari AS INT))          AS stockout_kunlari,
       COUNT(*) * 30                               AS jami_kunlar,
       SUM(yaroqsizlik_summasi)                    AS yillik_yaroqsizlik
FROM dbo.sotuvlar
GROUP BY dorixona_id;
GO

-- View nazorati: v_sinf_oylik = 3 sinf x 12 oy = 36 qator, v_sku_yillik = 60 qator
SELECT 'v_sinf_oylik'      AS view_nomi, COUNT(*) AS qatorlar, SUM(daromad)        AS daromad FROM dbo.v_sinf_oylik
UNION ALL
SELECT 'v_sku_yillik',      COUNT(*), SUM(yillik_daromad) FROM dbo.v_sku_yillik
UNION ALL
SELECT 'v_dorixona_yillik', COUNT(*), SUM(yillik_daromad) FROM dbo.v_dorixona_yillik;
GO
