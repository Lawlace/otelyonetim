def test_ana_sayfa_aciliyor(client):
    yanit = client.get("/")
    assert yanit.status_code == 200
    assert "Otel Yönetim Sistemi" in yanit.get_data(as_text=True)


def test_hakkinda_sayfasi_aciliyor(client):
    yanit = client.get("/hakkinda")
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Otel Kuralları" in html
    assert "7 gece ve üzeri" in html
