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
        "/kat-gorevlisi",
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
        "/oda-bakim-talebi/1",
        "/oda-bakim-tamamla/1",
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


def test_kullanimda_olan_oda_tipi_silinemez_ve_gecersiz_id_korunur(admin_client):
    admin_client.post(
        "/admin/oda-tipi-ekle",
        data={"ad": "Bahçe Süiti", "aciklama": "Özel bahçeli oda"},
    )
    admin_client.post(
        "/admin/oda-tipi-ekle",
        data={"ad": "Çatı Katı", "aciklama": "Teraslı çatı odası"},
    )

    admin_client.post(
        "/oda-ekle",
        data={"oda_no": "101", "tip": "Lüks Oda", "kapasite": "3", "gecelik_fiyat": "3500"},
    )
    admin_client.post(
        "/oda-ekle",
        data={"oda_no": "501", "tip": "Bahçe Süiti", "kapasite": "2", "gecelik_fiyat": "4500"},
    )
    admin_client.post(
        "/oda-ekle",
        data={"oda_no": "502", "tip": "Bahçe Süiti", "kapasite": "4", "gecelik_fiyat": "5500"},
    )

    tek_odali_sil = admin_client.post("/admin/oda-tipi-sil/3", follow_redirects=True)
    assert tek_odali_sil.status_code == 400
    tek_html = tek_odali_sil.get_data(as_text=True)
    assert "kullanımda olduğu için silinemez" in tek_html
    assert "<strong>Lüks Oda</strong>" in tek_html

    cok_odali_sil = admin_client.post("/admin/oda-tipi-sil/4", follow_redirects=True)
    assert cok_odali_sil.status_code == 400
    cok_html = cok_odali_sil.get_data(as_text=True)
    assert "2 odada kullanımda olduğu için silinemez" in cok_html
    assert "<strong>Bahçe Süiti</strong>" in cok_html

    kullanilmayan_sil = admin_client.post("/admin/oda-tipi-sil/5", follow_redirects=True)
    assert kullanilmayan_sil.status_code == 200
    assert "<strong>Çatı Katı</strong>" not in kullanilmayan_sil.get_data(as_text=True)

    gecersiz_id_sil = admin_client.post("/admin/oda-tipi-sil/999", follow_redirects=True)
    assert gecersiz_id_sil.status_code == 200
    gecersiz_html = gecersiz_id_sil.get_data(as_text=True)
    assert "<strong>Standart Oda</strong>" in gecersiz_html
    assert "<strong>Lüks Oda</strong>" in gecersiz_html
    assert "<strong>Bahçe Süiti</strong>" in gecersiz_html

    admin_client.post("/oda-sil/2")
    admin_client.post("/oda-sil/3")
    bosa_cikan_sil = admin_client.post("/admin/oda-tipi-sil/4", follow_redirects=True)
    assert bosa_cikan_sil.status_code == 200
    assert "<strong>Bahçe Süiti</strong>" not in bosa_cikan_sil.get_data(as_text=True)


def test_kat_gorevlisi_girisi_yetki_sinirlari_ve_temizlik_akisi(anon_client):
    giris_yanit = anon_client.post(
        "/giris",
        data={"eposta": "katgorevlisi@otel.com", "sifre": "gorevli123"},
    )
    assert giris_yanit.status_code == 302
    assert giris_yanit.headers["Location"].endswith("/kat-gorevlisi")

    with anon_client.session_transaction() as oturum:
        assert oturum.get("rol") == "kat_gorevlisi"

    assert anon_client.get("/kat-gorevlisi").status_code == 200
    assert anon_client.get("/odalar").status_code == 200

    yasakli_admin_get = ["/admin", "/kullanicilar", "/kullanici-ekle", "/oda-ekle", "/oda-guncelle/1", "/rapor"]
    for yol in yasakli_admin_get:
        assert anon_client.get(yol).status_code == 403

    yasakli_admin_post = [
        "/admin/oda-tipi-ekle",
        "/admin/oda-tipi-sil/1",
        "/kullanici-ekle",
        "/kullanici-sil/1",
        "/oda-ekle",
        "/oda-sil/1",
    ]
    for yol in yasakli_admin_post:
        assert anon_client.post(yol).status_code == 403


def test_kat_gorevlisi_sadece_bakim_ve_musait_gecisi_yapabilir(tmp_path):
    import sqlite3
    from app import app as flask_app
    from db import init_db

    test_db = str(tmp_path / "gorevli_akis.db")
    flask_app.config["TESTING"] = True
    flask_app.config["DATABASE"] = test_db
    init_db(test_db)

    baglanti = sqlite3.connect(test_db)
    baglanti.execute(
        "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, ?)",
        ("101", "Standart Oda", 2, 2000.0, "Müsait"),
    )
    baglanti.execute(
        "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, ?)",
        ("102", "Lüks Oda", 2, 3000.0, "Dolu"),
    )
    baglanti.commit()
    baglanti.close()

    istemci = flask_app.test_client()
    istemci.post("/giris", data={"eposta": "katgorevlisi@otel.com", "sifre": "gorevli123"})

    odalar_html = istemci.get("/odalar").get_data(as_text=True)
    assert "+ Yeni Oda Ekle" not in odalar_html
    assert "Dolu Yap" not in odalar_html
    assert "Düzenle" not in odalar_html

    bakima_al = istemci.post(
        "/oda-durum/1",
        data={"durum": "Bakımda", "hedef": "/kat-gorevlisi"},
        follow_redirects=True,
    )
    assert bakima_al.status_code == 200
    assert "Bakımda (Temizlik Gerekli)" in bakima_al.get_data(as_text=True)

    dolu_yap_engeli = istemci.post("/oda-durum/1", data={"durum": "Dolu"})
    assert dolu_yap_engeli.status_code == 403

    dolu_oda_mudahale_engeli = istemci.post("/oda-durum/2", data={"durum": "Müsait"})
    assert dolu_oda_mudahale_engeli.status_code == 403

    musait_yap = istemci.post(
        "/oda-durum/1",
        data={"durum": "Müsait", "hedef": "/kat-gorevlisi"},
        follow_redirects=True,
    )
    assert musait_yap.status_code == 200
    assert "Şu anda temizlik veya bakım bekleyen oda bulunmuyor." in musait_yap.get_data(as_text=True)


def test_resepsiyon_dolu_oda_bakim_talebi_ve_cikista_otomatik_bakim_akisi(tmp_path):
    import sqlite3
    from app import app as flask_app
    from db import init_db

    test_db = str(tmp_path / "resepsiyon_akis.db")
    flask_app.config["TESTING"] = True
    flask_app.config["DATABASE"] = test_db
    init_db(test_db)

    baglanti = sqlite3.connect(test_db)
    baglanti.execute(
        "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, ?)",
        ("101", "Standart Oda", 2, 2000.0, "Müsait"),
    )
    baglanti.execute(
        "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, ?)",
        ("102", "Lüks Oda", 2, 3000.0, "Dolu"),
    )
    baglanti.commit()
    baglanti.close()

    resepsiyon = flask_app.test_client()
    giris = resepsiyon.post(
        "/giris",
        data={"eposta": "resepsiyon@otel.com", "sifre": "resepsiyon123"},
    )
    assert giris.status_code == 302
    assert giris.headers["Location"].endswith("/")

    # Resepsiyon admin ve kat görevlisi paneline giremez
    assert resepsiyon.get("/admin").status_code == 403
    assert resepsiyon.get("/kat-gorevlisi").status_code == 403
    assert resepsiyon.post("/oda-bakim-tamamla/2").status_code == 403
    assert resepsiyon.post("/oda-sil/1").status_code == 403

    # Müsait odaya bakım talebi açılamaz
    assert resepsiyon.post("/oda-bakim-talebi/1").status_code == 400

    # 1) Resepsiyon dolu oda (102) için Bakım Talebi oluşturur
    odalar_ilk_html = resepsiyon.get("/odalar").get_data(as_text=True)
    assert "Bakım Talebi Oluştur" in odalar_ilk_html
    assert "Çıkış Yap (Müsait Yap)" in odalar_ilk_html

    talep_yanit = resepsiyon.post("/oda-bakim-talebi/2", follow_redirects=True)
    assert talep_yanit.status_code == 200
    assert "Bakım Talebi Var" in talep_yanit.get_data(as_text=True)

    # Kat görevlisi bu dolu oda için bakım talebini kendi panelinde görür ve tamamlar
    gorevli = flask_app.test_client()
    gorevli.post("/giris", data={"eposta": "katgorevlisi@otel.com", "sifre": "gorevli123"})

    assert gorevli.post("/oda-bakim-talebi/2").status_code == 403

    panel_talep_html = gorevli.get("/kat-gorevlisi").get_data(as_text=True)
    assert "<strong>102</strong>" in panel_talep_html
    assert "Dolu — Resepsiyon Bakım Talebi" in panel_talep_html

    talep_tamamla = gorevli.post(
        "/oda-bakim-tamamla/2",
        data={"hedef": "/kat-gorevlisi"},
        follow_redirects=True,
    )
    assert talep_tamamla.status_code == 200
    assert "Dolu — Resepsiyon Bakım Talebi" not in talep_tamamla.get_data(as_text=True)

    # 2) Resepsiyon dolu odayı (102) Müsait yaptığında (çıkış yaptığında) otomatik bakım talebi oluşur ve oda Bakımda olur
    cikis_yanit = resepsiyon.post(
        "/oda-durum/2",
        data={"durum": "Müsait"},
        follow_redirects=True,
    )
    assert cikis_yanit.status_code == 200
    cikis_html = cikis_yanit.get_data(as_text=True)
    assert "Kat Görevlisi Bakımında" in cikis_html

    # Resepsiyon bakımdaki odayı kendisi doğrudan Müsait yapamaz
    assert resepsiyon.post("/oda-durum/2", data={"durum": "Müsait"}).status_code == 403

    # Kat görevlisi bakımı görür, tamamlar ve oda Müsait olur
    panel_cikis_html = gorevli.get("/kat-gorevlisi").get_data(as_text=True)
    assert "<strong>102</strong>" in panel_cikis_html
    assert "Bakımda (Temizlik Gerekli)" in panel_cikis_html

    bakim_bitti = gorevli.post(
        "/oda-durum/2",
        data={"durum": "Müsait", "hedef": "/kat-gorevlisi"},
        follow_redirects=True,
    )
    assert bakim_bitti.status_code == 200
    assert "Şu anda temizlik veya bakım bekleyen oda bulunmuyor." in bakim_bitti.get_data(as_text=True)

    baglanti = sqlite3.connect(test_db)
    durum, bakim_talebi = baglanti.execute(
        "SELECT durum, bakim_talebi FROM odalar WHERE id = 2"
    ).fetchone()
    baglanti.close()
    assert durum == "Müsait"
    assert bakim_talebi == 0
