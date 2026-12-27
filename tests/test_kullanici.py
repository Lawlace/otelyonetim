def test_kullanici_sayfalari_aciliyor(client):
    assert client.get("/kullanicilar").status_code == 200
    assert client.get("/kullanici-ekle").status_code == 200
    assert client.get("/giris").status_code == 200


def test_kullanici_kayit_ekleme_basarili(client):
    yanit = client.post(
        "/kullanici-ekle",
        data={
            "ad_soyad": "Ahmet Demir",
            "eposta": "ahmet@ornek.com",
            "telefon": "05551112233",
            "sifre": "1234",
        },
        follow_redirects=True,
    )
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Ahmet Demir" in html
    assert "ahmet@ornek.com" in html


def test_ayni_eposta_ile_kayit_engellenir(client):
    veri = {
        "ad_soyad": "Zeynep Kaya",
        "eposta": "zeynep@ornek.com",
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
    sifirlama_post = client.post(
        "/sifremi-unuttum",
        data={"eposta": "a@b.com", "yeni_sifre": "x"},
    )
    assert sifirlama_post.status_code == 404

    client.post(
        "/kullanici-ekle",
        data={
            "ad_soyad": "Mehmet Esen",
            "eposta": "mehmet@ornek.com",
            "telefon": "05553334455",
            "sifre": "sifre123",
        },
    )
    hatali_giris = client.post(
        "/giris",
        data={"eposta": "mehmet@ornek.com", "sifre": "yanlis"},
    )
    assert hatali_giris.status_code == 401

    dogru_giris = client.post(
        "/giris",
        data={"eposta": "mehmet@ornek.com", "sifre": "sifre123"},
    )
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


def test_xss_kullanici_adi_ve_oda_tipi_aciklamasi_kacislanir(client):
    zararli_metin = "<script>alert(1)</script>"

    kullanici_yanit = client.post(
        "/kullanici-ekle",
        data={
            "ad_soyad": zararli_metin,
            "eposta": "xss@ornek.com",
            "telefon": "05557778899",
            "sifre": "1234",
        },
        follow_redirects=True,
    )
    assert kullanici_yanit.status_code == 200
    kullanici_html = kullanici_yanit.get_data(as_text=True)
    assert zararli_metin not in kullanici_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in kullanici_html

    oda_tipi_yanit = client.post(
        "/admin/oda-tipi-ekle",
        data={
            "ad": "Teras Süit",
            "aciklama": zararli_metin,
        },
        follow_redirects=True,
    )
    assert oda_tipi_yanit.status_code == 200
    oda_tipi_html = oda_tipi_yanit.get_data(as_text=True)
    assert zararli_metin not in oda_tipi_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in oda_tipi_html
