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
        "tip": "Suit Oda",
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


def test_oda_silme(client):
    client.post(
        "/oda-ekle",
        data={
            "oda_no": "301",
            "tip": "Suit Oda",
            "kapasite": "4",
            "gecelik_fiyat": "4000",
        },
    )

    sil = client.post("/oda-sil/1", follow_redirects=True)
    assert sil.status_code == 200
    assert "301" not in sil.get_data(as_text=True)
