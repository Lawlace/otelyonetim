import pytest


def test_ana_sayfa_aciliyor(client):
    yanit = client.get("/")
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Müsait Oda Ara" in html
    assert "Hızlı Erişim Menüsü" in html
    assert "Standart Oda" in html
    assert "Aile Odası" in html
    assert "Lüks Oda" in html
    assert "standart-oda.webp" in html


def test_hakkinda_sayfasi_aciliyor(client):
    yanit = client.get("/hakkinda")
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert "Otel Kuralları" in html
    assert "Oda Tipleri" in html


def test_statik_css_dosyasi_sunuluyor(client):
    yanit = client.get("/static/style.css")
    try:
        assert yanit.status_code == 200
        assert yanit.content_type.startswith("text/css")
        assert len(yanit.get_data(as_text=True)) > 0
    finally:
        yanit.close()


@pytest.mark.parametrize(
    "sayfa_yolu",
    [
        "/",
        "/hakkinda",
        "/odalar",
        "/musait-odalar",
        "/rezervasyonlar",
        "/kullanicilar",
        "/rapor",
        "/admin",
    ],
    ids=[
        "anasayfa",
        "hakkinda",
        "odalar",
        "musait_odalar",
        "rezervasyonlar",
        "kullanicilar",
        "rapor",
        "admin",
    ],
)
def test_ortak_sablon_kalitimi_navigasyon_ve_stil_baglantisi(client, sayfa_yolu):
    yanit = client.get(sayfa_yolu)
    assert yanit.status_code == 200
    html = yanit.get_data(as_text=True)
    assert '/static/style.css"' in html
    assert '<nav class="ust-menu">' in html
    assert 'href="/odalar"' in html
    assert 'href="/rezervasyonlar"' in html
    assert 'id="altBilgiBar"' in html
