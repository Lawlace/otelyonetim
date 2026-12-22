def test_ana_sayfa_aciliyor(client):
    yanit = client.get("/")
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Otel Yönetim Sistemi" in html
    assert "Hızlı Erişim Menüsü" in html
    assert "Standart Oda" in html
    assert "Aile Odası" in html
    assert "Suit Oda" in html
    assert "standart-oda.webp" in html


def test_hakkinda_sayfasi_aciliyor(client):
    yanit = client.get("/hakkinda")
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Otel Kuralları" in html
    assert "7 gece ve üzeri" in html
