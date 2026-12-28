import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app as flask_app
from db import init_db


def _test_uygulamasi_hazirla(tmp_path, db_adi="test_otel.db"):
    test_db = str(tmp_path / db_adi)
    flask_app.config["TESTING"] = True
    flask_app.config["DATABASE"] = test_db
    init_db(test_db)
    baglanti = sqlite3.connect(test_db)
    baglanti.executemany(
        """
        INSERT OR IGNORE INTO kullanicilar (ad_soyad, eposta, telefon, sifre, rol)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            ("Sistem Yöneticisi", "admin@otel.com", "05000000000", "admin123", "admin"),
            (
                "Kat Görevlisi",
                "katgorevlisi@otel.com",
                "05001112233",
                "gorevli123",
                "kat_gorevlisi",
            ),
            (
                "Resepsiyon Görevlisi",
                "resepsiyon@otel.com",
                "05002223344",
                "resepsiyon123",
                "resepsiyon",
            ),
        ],
    )
    baglanti.commit()
    baglanti.close()
    return test_db


@pytest.fixture
def client(tmp_path):
    test_db = _test_uygulamasi_hazirla(tmp_path)
    baglanti = sqlite3.connect(test_db)
    baglanti.execute("DELETE FROM kullanicilar")
    baglanti.execute("DELETE FROM sqlite_sequence WHERE name = 'kullanicilar'")
    baglanti.commit()
    baglanti.close()

    istemci = flask_app.test_client()
    with istemci.session_transaction() as oturum:
        oturum["kullanici_id"] = 999
        oturum["kullanici_ad"] = "Sistem Yöneticisi"
        oturum["rol"] = "admin"
    return istemci


@pytest.fixture
def anon_client(tmp_path):
    _test_uygulamasi_hazirla(tmp_path, "anon_otel.db")
    return flask_app.test_client()


@pytest.fixture
def admin_client(tmp_path):
    _test_uygulamasi_hazirla(tmp_path, "admin_otel.db")
    istemci = flask_app.test_client()
    istemci.post(
        "/giris",
        data={"eposta": "admin@otel.com", "sifre": "admin123"},
    )
    return istemci


@pytest.fixture
def user_client(tmp_path):
    test_db = _test_uygulamasi_hazirla(tmp_path, "user_otel.db")
    baglanti = sqlite3.connect(test_db)
    baglanti.execute(
        "INSERT INTO kullanicilar (ad_soyad, eposta, telefon, sifre, rol) VALUES (?, ?, ?, ?, ?)",
        ("Standart Misafir", "misafir@otel.com", "05551112233", "1234", "kullanici"),
    )
    baglanti.commit()
    baglanti.close()

    istemci = flask_app.test_client()
    istemci.post(
        "/giris",
        data={"eposta": "misafir@otel.com", "sifre": "1234"},
    )
    return istemci


@pytest.fixture
def gorevli_client(tmp_path):
    _test_uygulamasi_hazirla(tmp_path, "gorevli_otel.db")
    istemci = flask_app.test_client()
    istemci.post(
        "/giris",
        data={"eposta": "katgorevlisi@otel.com", "sifre": "gorevli123"},
    )
    return istemci


@pytest.fixture
def resepsiyon_client(tmp_path):
    _test_uygulamasi_hazirla(tmp_path, "resepsiyon_otel.db")
    istemci = flask_app.test_client()
    istemci.post(
        "/giris",
        data={"eposta": "resepsiyon@otel.com", "sifre": "resepsiyon123"},
    )
    return istemci
