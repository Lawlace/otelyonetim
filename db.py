import sqlite3
from flask import current_app


def baglan():
    db_yolu = current_app.config.get("DATABASE", "otel.db")
    baglanti = sqlite3.connect(db_yolu)
    baglanti.row_factory = sqlite3.Row
    baglanti.execute("PRAGMA foreign_keys = ON")
    odalar_tablosu = baglanti.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='odalar'"
    ).fetchone()
    if odalar_tablosu and not _sutun_var_mi(baglanti, "odalar", "bakim_talebi"):
        baglanti.execute(
            "ALTER TABLE odalar ADD COLUMN bakim_talebi INTEGER NOT NULL DEFAULT 0"
        )
        baglanti.commit()
    return baglanti


def _sutun_var_mi(baglanti, tablo_adi, sutun_adi):
    sutunlar = baglanti.execute(f"PRAGMA table_info({tablo_adi})").fetchall()
    return any(satir[1] == sutun_adi for satir in sutunlar)


def init_db(db_yolu="otel.db"):
    baglanti = sqlite3.connect(db_yolu)
    baglanti.execute("PRAGMA foreign_keys = ON")
    baglanti.executescript(
        """
        CREATE TABLE IF NOT EXISTS kullanicilar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad_soyad TEXT NOT NULL,
            eposta TEXT NOT NULL UNIQUE,
            telefon TEXT NOT NULL,
            sifre TEXT NOT NULL,
            rol TEXT NOT NULL DEFAULT 'kullanici'
        );

        CREATE TABLE IF NOT EXISTS oda_tipleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT NOT NULL UNIQUE,
            varsayilan_kapasite INTEGER NOT NULL DEFAULT 2,
            aciklama TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS odalar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            oda_no TEXT NOT NULL UNIQUE,
            tip TEXT NOT NULL,
            kapasite INTEGER NOT NULL,
            gecelik_fiyat REAL NOT NULL,
            durum TEXT NOT NULL DEFAULT 'Müsait',
            bakim_talebi INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS rezervasyonlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_id INTEGER NOT NULL,
            oda_id INTEGER NOT NULL,
            giris_tarihi TEXT NOT NULL,
            cikis_tarihi TEXT NOT NULL,
            kisi_sayisi INTEGER NOT NULL,
            toplam_fiyat REAL NOT NULL,
            telefon TEXT NOT NULL DEFAULT '',
            durum TEXT NOT NULL DEFAULT 'Onaylandı',
            FOREIGN KEY (kullanici_id) REFERENCES kullanicilar (id) ON DELETE CASCADE,
            FOREIGN KEY (oda_id) REFERENCES odalar (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS rezervasyon_misafirleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rezervasyon_id INTEGER NOT NULL,
            tc_no TEXT NOT NULL,
            ad TEXT NOT NULL,
            soyad TEXT NOT NULL,
            FOREIGN KEY (rezervasyon_id) REFERENCES rezervasyonlar (id) ON DELETE CASCADE
        );
        """
    )

    if not _sutun_var_mi(baglanti, "kullanicilar", "rol"):
        baglanti.execute(
            "ALTER TABLE kullanicilar ADD COLUMN rol TEXT NOT NULL DEFAULT 'kullanici'"
        )

    if not _sutun_var_mi(baglanti, "rezervasyonlar", "telefon"):
        baglanti.execute(
            "ALTER TABLE rezervasyonlar ADD COLUMN telefon TEXT NOT NULL DEFAULT ''"
        )

    if not _sutun_var_mi(baglanti, "odalar", "bakim_talebi"):
        baglanti.execute(
            "ALTER TABLE odalar ADD COLUMN bakim_talebi INTEGER NOT NULL DEFAULT 0"
        )

    oda_tipi_sayisi = baglanti.execute("SELECT COUNT(*) FROM oda_tipleri").fetchone()[0]
    if oda_tipi_sayisi == 0:
        varsayilan_tipler = [
            ("Standart Oda", 2, "Tek veya çift kişilik konforlu standart konaklama odası."),
            ("Aile Odası", 4, "Geniş aile konaklamaları için çok yataklı oda."),
            ("Lüks Oda", 3, "Özel oturma alanına sahip üst sınıf geniş oda."),
        ]
        baglanti.executemany(
            "INSERT INTO oda_tipleri (ad, varsayilan_kapasite, aciklama) VALUES (?, ?, ?)",
            varsayilan_tipler,
        )
    else:
        mevcut_luks = baglanti.execute(
            "SELECT id FROM oda_tipleri WHERE ad = 'Lüks Oda'"
        ).fetchone()
        if mevcut_luks is None:
            baglanti.execute(
                "UPDATE oda_tipleri SET ad = 'Lüks Oda' WHERE ad = 'Suit Oda'"
            )
    baglanti.execute("UPDATE odalar SET tip = 'Lüks Oda' WHERE tip = 'Suit Oda'")

    baglanti.execute(
        """
        UPDATE odalar
        SET durum = 'Dolu'
        WHERE durum = 'Müsait'
          AND id IN (
              SELECT oda_id FROM rezervasyonlar WHERE durum = 'Giriş Yapıldı'
          )
        """
    )

    baglanti.commit()
    baglanti.close()
