import sqlite3
from datetime import date, timedelta
from app import app as flask_app


def _gun(fark):
    return (date.today() + timedelta(days=fark)).isoformat()


def _ornek_veri_ekle(client):
    baglanti = sqlite3.connect(flask_app.config["DATABASE"])
    imlec = baglanti.execute(
        "INSERT INTO kullanicilar (ad_soyad, eposta, telefon, sifre) VALUES (?, ?, ?, ?)",
        ("Uğur Doğan", "ugur@ornek.com", "05551112233", "1234"),
    )
    kullanici_id = imlec.lastrowid
    baglanti.execute(
        "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, ?)",
        ("101", "Standart Oda", 2, 1500.0, "Müsait"),
    )
    baglanti.execute(
        "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, ?)",
        ("102", "Aile Odası", 3, 2500.0, "Bakımda"),
    )
    baglanti.commit()
    baglanti.close()

    with client.session_transaction() as oturum:
        oturum["kullanici_id"] = kullanici_id
        oturum["kullanici_ad"] = "Uğur Doğan"


def _gecerli_rezervasyon_verisi(oda_id="1", giris=None, cikis=None):
    return {
        "oda_id": oda_id,
        "telefon": "05551112233",
        "giris_tarihi": giris or _gun(1),
        "cikis_tarihi": cikis or _gun(4),
        "kisi_sayisi": "2",
        "tc_no": ["12345678901", "23456789012"],
        "ad": ["Ali", "Veli"],
        "soyad": ["Yılmaz", "Demir"],
    }


def test_rezervasyonlar_ve_ekle_sayfalari_aciliyor(client):
    assert client.get("/rezervasyonlar").status_code == 200
    assert client.get("/rezervasyon-ekle").status_code == 200


def test_uygun_odaya_rezervasyon_olusturma(client):
    _ornek_veri_ekle(client)
    yanit = client.post(
        "/rezervasyon-ekle",
        data=_gecerli_rezervasyon_verisi(),
        follow_redirects=True,
    )
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Ali Yılmaz, Veli Demir" in html
    assert "101" in html
    assert "4500.00 TL" in html


def test_cakisan_tarihte_rezervasyon_reddedilir(client):
    _ornek_veri_ekle(client)
    client.post(
        "/rezervasyon-ekle",
        data=_gecerli_rezervasyon_verisi(giris=_gun(10), cikis=_gun(15)),
    )

    cakisan_veri = _gecerli_rezervasyon_verisi(giris=_gun(12), cikis=_gun(18))
    cakisan_veri["kisi_sayisi"] = "1"
    cakisan_veri["tc_no"] = ["12345678901"]
    cakisan_veri["ad"] = ["Ali"]
    cakisan_veri["soyad"] = ["Yılmaz"]

    cakisan = client.post("/rezervasyon-ekle", data=cakisan_veri)
    assert cakisan.status_code == 400
    assert "zaten rezerve edilmiş" in cakisan.get_data(as_text=True)


def test_kapasite_asimi_veya_bakimdaki_oda_reddedilir(client):
    _ornek_veri_ekle(client)

    kapasite_veri = _gecerli_rezervasyon_verisi(giris=_gun(20), cikis=_gun(22))
    kapasite_veri["kisi_sayisi"] = "5"
    kapasite_asimi = client.post("/rezervasyon-ekle", data=kapasite_veri)
    assert kapasite_asimi.status_code == 400
    assert "kapasitesini" in kapasite_asimi.get_data(as_text=True)

    bakim_veri = _gecerli_rezervasyon_verisi(
        oda_id="2", giris=_gun(20), cikis=_gun(22)
    )
    bakimda = client.post("/rezervasyon-ekle", data=bakim_veri)
    assert bakimda.status_code == 400
    assert "Bakımda olan odaya" in bakimda.get_data(as_text=True)


def test_gecersiz_tc_veya_telefon_uzunlugu_reddedilir(client):
    _ornek_veri_ekle(client)

    kisa_tc = _gecerli_rezervasyon_verisi(giris=_gun(30), cikis=_gun(32))
    kisa_tc["tc_no"] = ["1234567890", "23456789012"]
    yanit_tc = client.post("/rezervasyon-ekle", data=kisa_tc)
    assert yanit_tc.status_code == 400
    assert "11 haneli rakam" in yanit_tc.get_data(as_text=True)

    kisa_tel = _gecerli_rezervasyon_verisi(giris=_gun(30), cikis=_gun(32))
    kisa_tel["telefon"] = "12345"
    yanit_tel = client.post("/rezervasyon-ekle", data=kisa_tel)
    assert yanit_tel.status_code == 400
    assert "10-11 hane" in yanit_tel.get_data(as_text=True)


def test_gecmis_tarihe_rezervasyon_reddedilir(client):
    _ornek_veri_ekle(client)
    gecmis_veri = _gecerli_rezervasyon_verisi(giris=_gun(-2), cikis=_gun(2))
    yanit = client.post("/rezervasyon-ekle", data=gecmis_veri)
    assert yanit.status_code == 400
    assert "Geçmiş bir tarihe rezervasyon yapılamaz" in yanit.get_data(as_text=True)


def test_rezervasyon_detay_sayfasi_ve_iptal_islemi(client):
    _ornek_veri_ekle(client)
    client.post(
        "/rezervasyon-ekle",
        data=_gecerli_rezervasyon_verisi(giris=_gun(40), cikis=_gun(42)),
    )

    detay = client.get("/rezervasyon/1")
    assert detay.status_code == 200
    detay_html = detay.get_data(as_text=True)
    assert "Onaylandı" in detay_html
    assert "05551112233" in detay_html
    assert "12345678901" in detay_html
    assert "Ali" in detay_html

    giris = client.post("/rezervasyon-giris/1", follow_redirects=True)
    assert giris.status_code == 200
    assert "Giriş Yapıldı" in giris.get_data(as_text=True)

    odalar_dolu_html = client.get("/odalar").get_data(as_text=True)
    assert '<span class="rozet rozet-altin">Dolu</span>' in odalar_dolu_html

    iptal = client.post("/rezervasyon-iptal/1", follow_redirects=True)
    assert iptal.status_code == 200
    assert "İptal Edildi" in iptal.get_data(as_text=True)

    odalar_musait_html = client.get("/odalar").get_data(as_text=True)
    assert '<span class="rozet rozet-altin">Dolu</span>' not in odalar_musait_html


def test_rezervasyon_checkout_odayi_bakim_listesine_dusurur(client):
    _ornek_veri_ekle(client)
    client.post(
        "/rezervasyon-ekle",
        data=_gecerli_rezervasyon_verisi(giris=_gun(45), cikis=_gun(47)),
    )
    client.post("/rezervasyon-giris/1")
    assert '<span class="rozet rozet-altin">Dolu</span>' in client.get("/odalar").get_data(as_text=True)

    cikis = client.post("/rezervasyon-cikis/1", follow_redirects=True)
    assert cikis.status_code == 200
    assert "Çıkış Yapıldı" in cikis.get_data(as_text=True)

    panel_html = client.get("/kat-gorevlisi").get_data(as_text=True)
    assert "<strong>101</strong>" in panel_html
    assert "Bakımda (Temizlik Gerekli)" in panel_html

    temizlik = client.post(
        "/oda-durum/1",
        data={"durum": "Müsait", "hedef": "/kat-gorevlisi"},
        follow_redirects=True,
    )
    assert temizlik.status_code == 200
    assert '<span class="rozet rozet-altin">Dolu</span>' not in client.get("/odalar").get_data(as_text=True)


def test_iptal_edilen_rezervasyona_giris_ve_dolu_oda_engellenir(client):
    _ornek_veri_ekle(client)

    client.post(
        "/rezervasyon-ekle",
        data=_gecerli_rezervasyon_verisi(giris=_gun(50), cikis=_gun(53)),
    )

    client.post("/rezervasyon-iptal/1")
    iptal_sonrasi_giris = client.post("/rezervasyon-giris/1")
    assert iptal_sonrasi_giris.status_code == 400
    assert "İptal edilmiş rezervasyona giriş yapılamaz" in iptal_sonrasi_giris.get_data(
        as_text=True
    )

    olmayan_giris = client.post("/rezervasyon-giris/999")
    assert olmayan_giris.status_code == 404


def _tek_kisilik(veri):
    veri["kisi_sayisi"] = "1"
    veri["tc_no"] = ["12345678901"]
    veri["ad"] = ["Ali"]
    veri["soyad"] = ["Yılmaz"]
    return veri


def test_bugun_dolu_oda_gelecekte_bos_araliga_rezerve_edilebilir(client):
    _ornek_veri_ekle(client)
    client.post("/oda-durum/1", data={"durum": "Dolu"})

    yanit = client.post(
        "/rezervasyon-ekle",
        data=_tek_kisilik(_gecerli_rezervasyon_verisi(giris=_gun(60), cikis=_gun(62))),
        follow_redirects=True,
    )
    assert yanit.status_code == 200
    assert "Ali Yılmaz" in yanit.get_data(as_text=True)


def test_cakisan_aralik_reddedilir_iptal_edilen_cakisma_sayilmaz(client):
    _ornek_veri_ekle(client)
    client.post(
        "/rezervasyon-ekle",
        data=_gecerli_rezervasyon_verisi(giris=_gun(70), cikis=_gun(74)),
    )

    cakisan = client.post(
        "/rezervasyon-ekle",
        data=_tek_kisilik(_gecerli_rezervasyon_verisi(giris=_gun(73), cikis=_gun(76))),
    )
    assert cakisan.status_code == 400
    assert "zaten rezerve edilmiş" in cakisan.get_data(as_text=True)

    bitisik = client.post(
        "/rezervasyon-ekle",
        data=_tek_kisilik(_gecerli_rezervasyon_verisi(giris=_gun(74), cikis=_gun(76))),
    )
    assert bitisik.status_code == 302

    client.post("/rezervasyon-iptal/1")
    iptal_sonrasi = client.post(
        "/rezervasyon-ekle",
        data=_tek_kisilik(_gecerli_rezervasyon_verisi(giris=_gun(70), cikis=_gun(73))),
    )
    assert iptal_sonrasi.status_code == 302
