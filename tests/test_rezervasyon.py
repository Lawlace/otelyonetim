import sqlite3
from app import app as flask_app


def _ornek_veri_ekle():
    baglanti = sqlite3.connect(flask_app.config["DATABASE"])
    baglanti.execute(
        "INSERT INTO kullanicilar (ad_soyad, eposta, telefon, sifre) VALUES (?, ?, ?, ?)",
        ("Uğur Doğan", "ugur@ornek.com", "05551112233", "1234"),
    )
    baglanti.execute(
        "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, ?)",
        ("101", "Standart", 2, 1500.0, "Müsait"),
    )
    baglanti.execute(
        "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, ?)",
        ("102", "Lüks", 3, 2500.0, "Bakımda"),
    )
    baglanti.commit()
    baglanti.close()


def test_rezervasyonlar_ve_ekle_sayfalari_aciliyor(client):
    assert client.get("/rezervasyonlar").status_code == 200
    assert client.get("/rezervasyon-ekle").status_code == 200


def test_uygun_odaya_rezervasyon_olusturma(client):
    _ornek_veri_ekle()
    yanit = client.post(
        "/rezervasyon-ekle",
        data={
            "kullanici_id": "1",
            "oda_id": "1",
            "giris_tarihi": "2026-06-01",
            "cikis_tarihi": "2026-06-04",
            "kisi_sayisi": "2",
        },
        follow_redirects=True,
    )
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Uğur Doğan" in html
    assert "101" in html
    assert "4500.00 TL" in html


def test_cakisan_tarihte_rezervasyon_reddedilir(client):
    _ornek_veri_ekle()
    client.post(
        "/rezervasyon-ekle",
        data={
            "kullanici_id": "1",
            "oda_id": "1",
            "giris_tarihi": "2026-06-10",
            "cikis_tarihi": "2026-06-15",
            "kisi_sayisi": "2",
        },
    )

    cakisan = client.post(
        "/rezervasyon-ekle",
        data={
            "kullanici_id": "1",
            "oda_id": "1",
            "giris_tarihi": "2026-06-12",
            "cikis_tarihi": "2026-06-18",
            "kisi_sayisi": "1",
        },
    )
    assert cakisan.status_code == 400
    assert "zaten rezerve edilmiş" in cakisan.get_data(as_text=True)


def test_kapasite_asimi_veya_bakimdaki_oda_reddedilir(client):
    _ornek_veri_ekle()

    kapasite_asimi = client.post(
        "/rezervasyon-ekle",
        data={
            "kullanici_id": "1",
            "oda_id": "1",
            "giris_tarihi": "2026-07-01",
            "cikis_tarihi": "2026-07-03",
            "kisi_sayisi": "5",
        },
    )
    assert kapasite_asimi.status_code == 400
    assert "kapasitesini" in kapasite_asimi.get_data(as_text=True)

    bakimda = client.post(
        "/rezervasyon-ekle",
        data={
            "kullanici_id": "1",
            "oda_id": "2",
            "giris_tarihi": "2026-07-01",
            "cikis_tarihi": "2026-07-03",
            "kisi_sayisi": "2",
        },
    )
    assert bakimda.status_code == 400
    assert "Bakımda olan odaya" in bakimda.get_data(as_text=True)


def test_rezervasyon_detay_sayfasi_ve_iptal_islemi(client):
    _ornek_veri_ekle()
    client.post(
        "/rezervasyon-ekle",
        data={
            "kullanici_id": "1",
            "oda_id": "1",
            "giris_tarihi": "2026-08-01",
            "cikis_tarihi": "2026-08-03",
            "kisi_sayisi": "2",
        },
    )

    detay = client.get("/rezervasyon/1")
    assert detay.status_code == 200
    assert "Onaylandı" in detay.get_data(as_text=True)

    giris = client.post("/rezervasyon-giris/1", follow_redirects=True)
    assert giris.status_code == 200
    assert "Giriş Yapıldı" in giris.get_data(as_text=True)

    iptal = client.post("/rezervasyon-iptal/1", follow_redirects=True)
    assert iptal.status_code == 200
    assert "İptal Edildi" in iptal.get_data(as_text=True)


def test_iptal_edilen_rezervasyona_giris_ve_dolu_oda_engellenir(client):
    _ornek_veri_ekle()

    client.post(
        "/rezervasyon-ekle",
        data={
            "kullanici_id": "1",
            "oda_id": "1",
            "giris_tarihi": "2026-09-01",
            "cikis_tarihi": "2026-09-04",
            "kisi_sayisi": "2",
        },
    )

    client.post("/rezervasyon-iptal/1")
    iptal_sonrasi_giris = client.post("/rezervasyon-giris/1")
    assert iptal_sonrasi_giris.status_code == 400
    assert "İptal edilmiş rezervasyona giriş yapılamaz" in iptal_sonrasi_giris.get_data(
        as_text=True
    )

    olmayan_giris = client.post("/rezervasyon-giris/999")
    assert olmayan_giris.status_code == 404

    client.post("/oda-durum/1", data={"durum": "Dolu"})
    dolu_oda_rez = client.post(
        "/rezervasyon-ekle",
        data={
            "kullanici_id": "1",
            "oda_id": "1",
            "giris_tarihi": "2026-09-10",
            "cikis_tarihi": "2026-09-12",
            "kisi_sayisi": "1",
        },
    )
    assert dolu_oda_rez.status_code == 400
    assert "Dolu durumda olan odaya" in dolu_oda_rez.get_data(as_text=True)

