def test_kullanici_sayfalari_aciliyor(client):
    assert client.get("/kullanicilar").status_code == 200
    assert client.get("/kullanici-ekle").status_code == 200
    assert client.get("/giris").status_code == 200


def test_kullanici_kayit_ekleme_basarili(client):
    yanit = client.post(
        "/kullanici-ekle",
        data={
            "ad_soyad": "Faruk Esen",
            "eposta": "faruk@ornek.com",
            "telefon": "05551112233",
            "sifre": "1234",
        },
        follow_redirects=True,
    )
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Faruk Esen" in html
    assert "faruk@ornek.com" in html


def test_ayni_eposta_ile_kayit_engellenir(client):
    veri = {
        "ad_soyad": "Uğur Dogan",
        "eposta": "ugur@dogan.com",
        "telefon": "05552223344",
        "sifre": "1234",
    }
    client.post("/kullanici-ekle", data=veri)

    ikinci_yanit = client.post("/kullanici-ekle", data=veri)
    assert ikinci_yanit.status_code == 400
    assert "Bu e-posta adresi zaten kayıtlı" in ikinci_yanit.get_data(as_text=True)


def test_sifre_sifirlama_kaldirildi_giris_normal_calisir(client):
    giris_html = client.get("/giris").get_data(as_text=True)
    assert "/sifremi-unuttum" not in giris_html
    assert "Şifremi Unuttum" not in giris_html

    assert client.get("/sifremi-unuttum").status_code == 404
    assert client.post("/sifremi-unuttum", data={"eposta": "a@b.com", "yeni_sifre": "x"}).status_code == 404

    client.post(
        "/kullanici-ekle",
        data={
            "ad_soyad": "Mehmet Esen",
            "eposta": "mehmet@ornek.com",
            "telefon": "05553334455",
            "sifre": "sifre123",
        },
    )
    hatali_giris = client.post("/giris", data={"eposta": "mehmet@ornek.com", "sifre": "yanlis"})
    assert hatali_giris.status_code == 401

    dogru_giris = client.post("/giris", data={"eposta": "mehmet@ornek.com", "sifre": "sifre123"})
    assert dogru_giris.status_code == 302
    assert dogru_giris.headers["Location"].endswith("/")


def test_kullanici_silme(client):
    client.post(
        "/kullanici-ekle",
        data={
            "ad_soyad": "Silinecek Kişi",
            "eposta": "sil@ornek.com",
            "telefon": "05554445566",
            "sifre": "1234",
        },
    )

    sil_yanit = client.post("/kullanici-sil/1", follow_redirects=True)
    assert sil_yanit.status_code == 200
    assert "sil@ornek.com" not in sil_yanit.get_data(as_text=True)


def test_eposta_buyuk_kucuk_harf_ve_bosluk_duzeltmesi(client):
    yanit = client.post(
        "/kullanici-ekle",
        data={
            "ad_soyad": "  Ali   Yılmaz  ",
            "eposta": "  Ali@Ornek.COM  ",
            "telefon": "05559998877",
            "sifre": "1234",
        },
        follow_redirects=True,
    )
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Ali Yılmaz" in html
    assert "ali@ornek.com" in html

    tekrar = client.post(
        "/kullanici-ekle",
        data={
            "ad_soyad": "Ali Yılmaz",
            "eposta": "ALI@ornek.com",
            "telefon": "05559998877",
            "sifre": "1234",
        },
    )
    assert tekrar.status_code == 400
    assert "Bu e-posta adresi zaten kayıtlı" in tekrar.get_data(as_text=True)
