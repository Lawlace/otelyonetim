import pytest
from datetime import date, timedelta
from routes_arama_fiyat import konaklama_hesapla


def _gun(fark):
    return (date.today() + timedelta(days=fark)).isoformat()


def test_standart_konaklama_fiyat_hesabi():
    sonuc = konaklama_hesapla("2026-12-20", "2026-12-24", 1500.0)
    assert sonuc["gece_sayisi"] == 4
    assert sonuc["toplam_fiyat"] == 6000.0
    assert sonuc["indirim_uygulandi"] is False


def test_sinir_deger_6_gece_indirimsiz_7_gece_indirimli():
    alti_gece = konaklama_hesapla("2026-12-10", "2026-12-16", 1000.0)
    assert alti_gece["gece_sayisi"] == 6
    assert alti_gece["indirim_uygulandi"] is False
    assert alti_gece["toplam_fiyat"] == 6000.0

    yedi_gece = konaklama_hesapla("2026-12-10", "2026-12-17", 1000.0)
    assert yedi_gece["gece_sayisi"] == 7
    assert yedi_gece["indirim_uygulandi"] is True
    assert yedi_gece["toplam_fiyat"] == 6300.0


def test_cikis_tarihi_giris_tarihinden_kucuk_esit_hatasi(client):
    with pytest.raises(ValueError):
        konaklama_hesapla("2026-12-20", "2026-12-20", 1000.0)

    with pytest.raises(ValueError):
        konaklama_hesapla("2026-12-22", "2026-12-20", 1000.0)

    with pytest.raises(ValueError):
        konaklama_hesapla("2026-12-20", "2026-12-22", 0)

    yanit = client.get(
        f"/musait-odalar?giris_tarihi={_gun(5)}&cikis_tarihi={_gun(3)}&kisi_sayisi=2"
    )
    assert yanit.status_code == 400
    assert "Çıkış tarihi giriş tarihinden sonra olmalıdır" in yanit.get_data(as_text=True)


def test_gecmis_tarihte_musait_oda_sorgusu_reddedilir(client):
    yanit = client.get(
        f"/musait-odalar?giris_tarihi={_gun(-2)}&cikis_tarihi={_gun(2)}&kisi_sayisi=2"
    )
    assert yanit.status_code == 400
    assert "Geçmiş bir tarih için müsaitlik sorgulanamaz" in yanit.get_data(as_text=True)


def test_musait_odalar_sayfasi_dolu_ve_bakimdaki_odalari_gizler(client):
    client.post(
        "/kullanici-ekle",
        data={
            "ad_soyad": "Test Misafir",
            "eposta": "test@otel.com",
            "telefon": "05550001122",
            "sifre": "1234",
        },
    )

    client.post(
        "/oda-ekle",
        data={"oda_no": "101", "tip": "Standart Oda", "kapasite": "2", "gecelik_fiyat": "1000"},
    )
    client.post(
        "/oda-ekle",
        data={"oda_no": "102", "tip": "Aile Odası", "kapasite": "2", "gecelik_fiyat": "2000"},
    )
    client.post(
        "/oda-ekle",
        data={"oda_no": "103", "tip": "Lüks Oda", "kapasite": "4", "gecelik_fiyat": "3000"},
    )

    client.post("/oda-durum/2")
    with client.session_transaction() as oturum:
        oturum["kullanici_id"] = 1
    giris = _gun(2)
    cikis = _gun(5)
    client.post(
        "/rezervasyon-ekle",
        data={
            "oda_id": "1",
            "telefon": "05550001122",
            "giris_tarihi": giris,
            "cikis_tarihi": cikis,
            "kisi_sayisi": "2",
            "tc_no": ["12345678901", "23456789012"],
            "ad": ["Test", "Misafir"],
            "soyad": ["Bir", "İki"],
        },
    )

    yanit = client.get(
        f"/musait-odalar?giris_tarihi={giris}&cikis_tarihi={cikis}&kisi_sayisi=2"
    )
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)

    assert "<td>103</td>" in html
    assert "9000.00 TL" in html
    assert "<td>101</td>" not in html
    assert "<td>102</td>" not in html


def test_tarihli_arama_bugunku_dolu_durumuna_degil_cakismaya_bakar(client):
    client.post(
        "/oda-ekle",
        data={"oda_no": "301", "tip": "Standart Oda", "kapasite": "2", "gecelik_fiyat": "1000"},
    )
    client.post(
        "/oda-ekle",
        data={"oda_no": "302", "tip": "Aile Odası", "kapasite": "2", "gecelik_fiyat": "2000"},
    )
    client.post("/oda-durum/1", data={"durum": "Dolu"})
    client.post("/oda-durum/2", data={"durum": "Bakımda"})
    client.post(
        "/kullanici-ekle",
        data={"ad_soyad": "Test Misafir", "eposta": "t@otel.com", "telefon": "05550001122", "sifre": "1234"},
    )
    with client.session_transaction() as oturum:
        oturum["kullanici_id"] = 1

    def rez(giris, cikis):
        return client.post(
            "/rezervasyon-ekle",
            data={
                "oda_id": "1",
                "telefon": "05550001122",
                "giris_tarihi": giris,
                "cikis_tarihi": cikis,
                "kisi_sayisi": "1",
                "tc_no": ["12345678901"],
                "ad": ["Test"],
                "soyad": ["Misafir"],
            },
        )

    def ara(giris, cikis):
        return client.get(
            f"/musait-odalar?giris_tarihi={giris}&cikis_tarihi={cikis}&kisi_sayisi=1"
        ).get_data(as_text=True)

    bos_aralik = ara(_gun(10), _gun(12))
    assert "<td>301</td>" in bos_aralik
    assert "<td>302</td>" not in bos_aralik
    assert rez(_gun(10), _gun(12)).status_code == 302

    cakisan = ara(_gun(11), _gun(13))
    assert "<td>301</td>" not in cakisan

    assert "<td>301</td>" in ara(_gun(12), _gun(14))

    client.post("/rezervasyon-iptal/1")
    assert "<td>301</td>" in ara(_gun(11), _gun(13))


def test_rapor_sayfasi_acilir_ve_dogru_hesaplar(client):
    client.post(
        "/kullanici-ekle",
        data={
            "ad_soyad": "Rapor Misafir",
            "eposta": "rapor@otel.com",
            "telefon": "05559998877",
            "sifre": "1234",
        },
    )
    client.post(
        "/oda-ekle",
        data={"oda_no": "201", "tip": "Standart Oda", "kapasite": "2", "gecelik_fiyat": "1000"},
    )
    client.post(
        "/oda-ekle",
        data={"oda_no": "202", "tip": "Aile Odası", "kapasite": "3", "gecelik_fiyat": "2000"},
    )
    client.post("/oda-durum/2")
    with client.session_transaction() as oturum:
        oturum["kullanici_id"] = 1

    client.post(
        "/rezervasyon-ekle",
        data={
            "oda_id": "1",
            "telefon": "05559998877",
            "giris_tarihi": _gun(2),
            "cikis_tarihi": _gun(5),
            "kisi_sayisi": "2",
            "tc_no": ["12345678901", "23456789012"],
            "ad": ["Rapor", "Misafir"],
            "soyad": ["Bir", "İki"],
        },
    )

    yanit = client.get("/rapor")
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Otel Doluluk ve Gelir Raporu" in html
    assert "3000.00 TL" in html
    assert "%50.0" in html
