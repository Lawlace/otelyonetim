import os
import sqlite3
from flask import current_app


def baglan():
    db_yolu = current_app.config.get("DATABASE", "otel.db")
    baglanti = sqlite3.connect(db_yolu)
    baglanti.row_factory = sqlite3.Row
    baglanti.execute("PRAGMA foreign_keys = ON")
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

    varsayilan_adminler = [
        ("Sistem Yöneticisi", "admin@otel.com", "05000000000", "admin123", "admin"),
        ("Caner Balım", "cnrblm@usr.aku.edu.tr", "+90 506 903 07 28", "caner123", "admin"),
    ]
    baglanti.executemany(
        """
        INSERT OR IGNORE INTO kullanicilar (ad_soyad, eposta, telefon, sifre, rol)
        VALUES (?, ?, ?, ?, ?)
        """,
        varsayilan_adminler,
    )
    baglanti.executemany(
        "UPDATE kullanicilar SET rol = 'admin' WHERE eposta = ?",
        [(a[1],) for a in varsayilan_adminler],
    )

    baglanti.execute(
        """
        INSERT OR IGNORE INTO kullanicilar (ad_soyad, eposta, telefon, sifre, rol)
        VALUES (?, ?, ?, ?, ?)
        """,
        ("Kat Görevlisi", "katgorevlisi@otel.com", "05001112233", "gorevli123", "kat_gorevlisi"),
    )
    baglanti.execute(
        "UPDATE kullanicilar SET rol = 'kat_gorevlisi' WHERE eposta = ?",
        ("katgorevlisi@otel.com",),
    )

    baglanti.execute(
        """
        INSERT OR IGNORE INTO kullanicilar (ad_soyad, eposta, telefon, sifre, rol)
        VALUES (?, ?, ?, ?, ?)
        """,
        ("Resepsiyon Görevlisi", "resepsiyon@otel.com", "05002223344", "resepsiyon123", "resepsiyon"),
    )
    baglanti.execute(
        "UPDATE kullanicilar SET rol = 'resepsiyon' WHERE eposta = ?",
        ("resepsiyon@otel.com",),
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

    if os.path.basename(str(db_yolu)) == "otel.db":
        oda_sayisi = baglanti.execute("SELECT COUNT(*) FROM odalar").fetchone()[0]
        if oda_sayisi == 0:
            baslangic_odalar = [
                ("101", "Standart Oda", 2, 2000.0, "Müsait"),
                ("102", "Standart Oda", 2, 2000.0, "Müsait"),
                ("103", "Standart Oda", 2, 2000.0, "Müsait"),
                ("104", "Standart Oda", 2, 2000.0, "Müsait"),
                ("105", "Standart Oda", 2, 2000.0, "Müsait"),
                ("106", "Lüks Oda", 2, 2750.0, "Müsait"),
                ("107", "Lüks Oda", 2, 2750.0, "Müsait"),
                ("108", "Lüks Oda", 2, 2750.0, "Müsait"),
                ("201", "Aile Odası", 3, 3000.0, "Müsait"),
                ("202", "Aile Odası", 3, 3000.0, "Müsait"),
                ("203", "Aile Odası", 3, 3000.0, "Müsait"),
                ("204", "Aile Odası", 3, 3000.0, "Müsait"),
                ("205", "Aile Odası", 4, 4000.0, "Müsait"),
                ("206", "Aile Odası", 4, 4000.0, "Müsait"),
            ]
            baglanti.executemany(
                "INSERT OR IGNORE INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, ?)",
                baslangic_odalar,
            )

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
