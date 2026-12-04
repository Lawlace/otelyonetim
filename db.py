import sqlite3
from flask import current_app


def baglan():
    db_yolu = current_app.config.get("DATABASE", "otel.db")
    baglanti = sqlite3.connect(db_yolu)
    baglanti.row_factory = sqlite3.Row
    return baglanti


def init_db(db_yolu="otel.db"):
    baglanti = sqlite3.connect(db_yolu)
    baglanti.executescript(
        """
        CREATE TABLE IF NOT EXISTS kullanicilar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad_soyad TEXT NOT NULL,
            eposta TEXT NOT NULL UNIQUE,
            telefon TEXT NOT NULL,
            sifre TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS odalar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            oda_no TEXT NOT NULL UNIQUE,
            tip TEXT NOT NULL,
            kapasite INTEGER NOT NULL,
            gecelik_fiyat REAL NOT NULL,
            durum TEXT NOT NULL DEFAULT 'Müsait'
        );

        CREATE TABLE IF NOT EXISTS rezervasyonlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_id INTEGER NOT NULL,
            oda_id INTEGER NOT NULL,
            giris_tarihi TEXT NOT NULL,
            cikis_tarihi TEXT NOT NULL,
            kisi_sayisi INTEGER NOT NULL,
            toplam_fiyat REAL NOT NULL,
            durum TEXT NOT NULL DEFAULT 'Onaylandı'
        );
        """
    )
    baglanti.commit()
    baglanti.close()
