import sqlite3
from datetime import date, timedelta

from app import app as flask_app


def test_odalar_ve_oda_ekle_sayfalari_aciliyor(client):
    assert client.get("/odalar").status_code == 200
    assert client.get("/oda-ekle").status_code == 200


def test_yeni_oda_ekleme_basarili(client):
    yanit = client.post(
        "/oda-ekle",
        data={
            "oda_no": "101",
            "tip": "Standart Oda",
            "kapasite": "2",
            "gecelik_fiyat": "1500",
        },
        follow_redirects=True,
    )
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "101" in html
    assert "Standart Oda" in html
    assert "1500.00 TL" in html


def test_negatif_fiyat_veya_ayni_oda_no_engellenir(client):
    negatif = client.post(
        "/oda-ekle",
        data={
            "oda_no": "102",
            "tip": "Aile Odası",
            "kapasite": "4",
            "gecelik_fiyat": "-500",
        },
    )
    assert negatif.status_code == 400
    assert "büyük olmalıdır" in negatif.get_data(as_text=True)

    veri = {
        "oda_no": "103",
        "tip": "Lüks Oda",
        "kapasite": "4",
        "gecelik_fiyat": "3000",
    }
    client.post("/oda-ekle", data=veri)
    tekrar = client.post("/oda-ekle", data=veri)
    assert tekrar.status_code == 400
    assert "zaten kayıtlı" in tekrar.get_data(as_text=True)


def test_oda_guncelleme_sayfasi_ve_bakima_alma(client):
    client.post(
        "/oda-ekle",
        data={
            "oda_no": "201",
            "tip": "Standart Oda",
            "kapasite": "2",
            "gecelik_fiyat": "1200",
        },
    )

    sayfa = client.get("/oda-guncelle/1")
    assert sayfa.status_code == 200
    assert "201" in sayfa.get_data(as_text=True)

    guncelle = client.post(
        "/oda-guncelle/1",
        data={
            "oda_no": "201",
            "tip": "Aile Odası",
            "kapasite": "4",
            "gecelik_fiyat": "2200",
            "durum": "Müsait",
        },
        follow_redirects=True,
    )
    assert guncelle.status_code == 200
    assert "Aile Odası" in guncelle.get_data(as_text=True)
    assert "2200.00 TL" in guncelle.get_data(as_text=True)

    bakim = client.post("/oda-durum/1", follow_redirects=True)
    assert bakim.status_code == 200
    assert "Bakımda" in bakim.get_data(as_text=True)

    dolu = client.post(
        "/oda-guncelle/1",
        data={
            "oda_no": "201",
            "tip": "Aile Odası",
            "kapasite": "4",
            "gecelik_fiyat": "2200",
            "durum": "Dolu",
        },
        follow_redirects=True,
    )
    assert dolu.status_code == 200
    assert "Dolu" in dolu.get_data(as_text=True)


def test_oda_silme_musait_ve_bakimda_basarili(client):
    client.post(
        "/oda-ekle",
        data={
            "oda_no": "301",
            "tip": "Lüks Oda",
            "kapasite": "4",
            "gecelik_fiyat": "4000",
        },
    )
    client.post(
        "/oda-ekle",
        data={
            "oda_no": "302",
            "tip": "Standart Oda",
            "kapasite": "2",
            "gecelik_fiyat": "2000",
        },
    )
    client.post("/oda-durum/2")

    sil_musait = client.post("/oda-sil/1", follow_redirects=True)
    assert sil_musait.status_code == 200
    assert "301" not in sil_musait.get_data(as_text=True)

    sil_bakimda = client.post("/oda-sil/2", follow_redirects=True)
    assert sil_bakimda.status_code == 200
    assert "302" not in sil_bakimda.get_data(as_text=True)

    olmayan_sil = client.post("/oda-sil/999", follow_redirects=True)
    assert olmayan_sil.status_code == 200
    assert "silindi" not in olmayan_sil.get_data(as_text=True).lower()


def test_dolu_oda_silinemez_ve_rezervasyon_korunur(client):
    giris = (date.today() + timedelta(days=1)).isoformat()
    cikis = (date.today() + timedelta(days=3)).isoformat()

    baglanti = sqlite3.connect(flask_app.config["DATABASE"])
    baglanti.execute(
        "INSERT INTO kullanicilar (ad_soyad, eposta, telefon, sifre, rol) VALUES (?, ?, ?, ?, ?)",
        (
            "Konaklayan Misafir",
            "konaklayan@otel.com",
            "05551112233",
            "1234",
            "kullanici",
        ),
    )
    baglanti.execute(
        "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, ?)",
        ("401", "Lüks Oda", 2, 3500.0, "Dolu"),
    )
    baglanti.execute(
        """
        INSERT INTO rezervasyonlar
            (kullanici_id, oda_id, giris_tarihi, cikis_tarihi, kisi_sayisi, toplam_fiyat, telefon, durum)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (1, 1, giris, cikis, 1, 7000.0, "05551112233", "Giriş Yapıldı"),
    )
    baglanti.commit()
    baglanti.close()

    yanit = client.post("/oda-sil/1", follow_redirects=True)
    assert yanit.status_code == 400
    html = yanit.get_data(as_text=True)
    assert "Dolu odalar silinemez." in html
    assert "401" in html

    baglanti = sqlite3.connect(flask_app.config["DATABASE"])
    oda_sayisi = baglanti.execute("SELECT COUNT(*) FROM odalar WHERE id = 1").fetchone()[0]
    rez_sayisi = baglanti.execute("SELECT COUNT(*) FROM rezervasyonlar WHERE oda_id = 1").fetchone()[0]
    baglanti.close()

    assert oda_sayisi == 1
    assert rez_sayisi == 1
