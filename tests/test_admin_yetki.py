def test_giris_yapmadan_korumali_sayfalara_erisilemez(anon_client):
    assert anon_client.get("/giris").status_code == 200
    kaldirilan = anon_client.get("/sifremi-unuttum")
    assert kaldirilan.status_code == 302
    assert kaldirilan.headers["Location"].endswith("/giris")

    korumali_yollar = [
        "/",
        "/odalar",
        "/musait-odalar",
        "/rezervasyonlar",
        "/rezervasyon-ekle",
        "/hakkinda",
        "/admin",
        "/kullanicilar",
        "/oda-ekle",
        "/rapor",
    ]
    for yol in korumali_yollar:
        yanit = anon_client.get(yol)
        assert yanit.status_code == 302
        assert yanit.headers["Location"].endswith("/giris")


def test_varsayilan_admin_girisi_rol_oturumu_ve_cikis(anon_client):
    giris_yanit = anon_client.post(
        "/giris",
        data={"eposta": "admin@otel.com", "sifre": "admin123"},
    )
    assert giris_yanit.status_code == 302
    assert giris_yanit.headers["Location"].endswith("/admin")

    with anon_client.session_transaction() as oturum:
        assert oturum.get("rol") == "admin"

    assert anon_client.get("/admin").status_code == 200

    cikis_yanit = anon_client.get("/cikis")
    assert cikis_yanit.status_code == 302
    assert cikis_yanit.headers["Location"].endswith("/giris")

    sonrasi = anon_client.get("/")
    assert sonrasi.status_code == 302
    assert sonrasi.headers["Location"].endswith("/giris")


def test_normal_kullanici_genel_sayfalara_girer_admin_sayfalarindan_engellenir(user_client):
    acik_oturum_yollari = [
        "/",
        "/odalar",
        "/musait-odalar",
        "/rezervasyonlar",
        "/rezervasyon-ekle",
        "/hakkinda",
    ]
    for yol in acik_oturum_yollari:
        assert user_client.get(yol).status_code == 200

    yasakli_get_yollari = [
        "/admin",
        "/kullanicilar",
        "/kullanici-ekle",
        "/oda-ekle",
        "/oda-guncelle/1",
        "/rapor",
    ]
    for yol in yasakli_get_yollari:
        yanit = user_client.get(yol)
        assert yanit.status_code == 403
        assert "yetkiniz yok" in yanit.get_data(as_text=True)

    yasakli_post_yollari = [
        "/admin/oda-tipi-ekle",
        "/admin/oda-tipi-sil/1",
        "/kullanici-ekle",
        "/kullanici-sil/1",
        "/oda-ekle",
        "/oda-sil/1",
        "/oda-durum/1",
    ]
    for yol in yasakli_post_yollari:
        assert user_client.post(yol).status_code == 403


def test_admin_paneli_ozet_kartlari_ve_varsayilan_oda_tipleri(admin_client):
    yanit = admin_client.get("/admin")
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Yönetici (Admin) Paneli" in html
    assert "Toplam Beklenen Gelir" in html
    assert "Standart Oda" in html
    assert "Aile Odası" in html
    assert "Lüks Oda" in html
    assert "Varsayılan Kapasite" not in html


def test_admin_dinamik_oda_tipi_ekleme_dogrulama_ve_silme(admin_client):
    ekle_yanit = admin_client.post(
        "/admin/oda-tipi-ekle",
        data={
            "ad": "Panoramik Süit",
            "aciklama": "Panoramik manzaralı özel süit",
        },
        follow_redirects=True,
    )
    assert ekle_yanit.status_code == 200
    assert "Panoramik Süit" in ekle_yanit.get_data(as_text=True)

    oda_form_html = admin_client.get("/oda-ekle").get_data(as_text=True)
    assert "Panoramik Süit" in oda_form_html

    oda_kayit = admin_client.post(
        "/oda-ekle",
        data={
            "oda_no": "901",
            "tip": "Panoramik Süit",
            "kapasite": "5",
            "gecelik_fiyat": "7500",
        },
        follow_redirects=True,
    )
    assert oda_kayit.status_code == 200
    assert "901" in oda_kayit.get_data(as_text=True)
    assert "Panoramik Süit" in oda_kayit.get_data(as_text=True)

    tekrar_yanit = admin_client.post(
        "/admin/oda-tipi-ekle",
        data={"ad": "panoramik süit", "varsayilan_kapasite": "4", "aciklama": ""},
    )
    assert tekrar_yanit.status_code == 400
    assert "Bu oda tipi zaten kayıtlı" in tekrar_yanit.get_data(as_text=True)

    bos_ad = admin_client.post(
        "/admin/oda-tipi-ekle",
        data={"ad": "   ", "varsayilan_kapasite": "2", "aciklama": ""},
    )
    assert bos_ad.status_code == 400

    gecersiz_kapasite = admin_client.post(
        "/admin/oda-tipi-ekle",
        data={"ad": "Teras Oda", "varsayilan_kapasite": "0", "aciklama": ""},
    )
    assert gecersiz_kapasite.status_code == 400

    sil_yanit = admin_client.post("/admin/oda-tipi-sil/4", follow_redirects=True)
    assert sil_yanit.status_code == 200
    assert "Panoramik Süit" not in sil_yanit.get_data(as_text=True)
