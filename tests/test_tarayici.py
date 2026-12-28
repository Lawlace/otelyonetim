import socket
import sqlite3
import threading
import uuid
from datetime import date, timedelta

import pytest
from werkzeug.serving import make_server

from app import app as flask_app
from db import init_db

try:
    from playwright.sync_api import expect, sync_playwright
except ModuleNotFoundError:
    expect = None
    sync_playwright = None

TABAN_URL = "http://127.0.0.1:5000"


def _port_acik_mi(host="127.0.0.1", port=5000):
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def _e2e_hesaplarini_hazirla(db_yolu):
    baglanti = sqlite3.connect(db_yolu)
    baglanti.executemany(
        """
        INSERT OR IGNORE INTO kullanicilar (ad_soyad, eposta, telefon, sifre, rol)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            ("Sistem Yöneticisi", "admin@otel.com", "05000000000", "admin123", "admin"),
            ("Kat Görevlisi", "katgorevlisi@otel.com", "05001112233", "gorevli123", "kat_gorevlisi"),
        ],
    )
    baglanti.commit()
    baglanti.close()


@pytest.fixture(scope="module", autouse=True)
def canli_sunucu(tmp_path_factory):
    if sync_playwright is None:
        pytest.skip("Playwright kurulu degil.")

    if _port_acik_mi():
        _e2e_hesaplarini_hazirla(flask_app.config.get("DATABASE", "otel.db"))
        yield TABAN_URL
        return

    onceki_db = flask_app.config.get("DATABASE", "otel.db")
    onceki_test = flask_app.config.get("TESTING", False)
    gecici_db = str(tmp_path_factory.mktemp("tarayici_e2e") / "e2e_otel.db")

    flask_app.config["TESTING"] = False
    flask_app.config["DATABASE"] = gecici_db
    init_db(gecici_db)
    _e2e_hesaplarini_hazirla(gecici_db)

    sunucu = make_server("127.0.0.1", 5000, flask_app, threaded=True)
    is_parcasi = threading.Thread(target=sunucu.serve_forever, daemon=True)
    is_parcasi.start()
    try:
        yield TABAN_URL
    finally:
        sunucu.shutdown()
        sunucu.server_close()
        flask_app.config["DATABASE"] = onceki_db
        flask_app.config["TESTING"] = onceki_test


def _admin_girisi_yap(sayfa):
    sayfa.goto(f"{TABAN_URL}/giris")
    expect(sayfa.get_by_role("heading", name="Kullanıcı Girişi")).to_be_visible()
    sayfa.get_by_label("E-posta:").fill("admin@otel.com")
    sayfa.get_by_label("Şifre:").fill("admin123")
    sayfa.get_by_role("button", name="Giriş Yap").click()
    expect(sayfa.get_by_role("heading", name="Yönetici (Admin) Paneli")).to_be_visible()


def _yeni_oda_olustur(sayfa, oda_no, tip="Standart Oda", kapasite="2", fiyat="2500"):
    sayfa.goto(f"{TABAN_URL}/oda-ekle")
    expect(sayfa.get_by_role("heading", name="Yeni Oda Ekle")).to_be_visible()
    sayfa.get_by_label("Oda No:").fill(oda_no)
    sayfa.get_by_label("Oda Tipi:").select_option(tip)
    sayfa.get_by_label("Kapasite (Kişi):").fill(kapasite)
    sayfa.get_by_label("Gecelik Fiyat (TL):").fill(fiyat)
    sayfa.get_by_role("button", name="Odayı Kaydet").click()
    expect(sayfa.get_by_role("heading", name="Odalar")).to_be_visible()


def test_zorunlu_giris_yonlendirmesi_ve_admin_girisi():
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        sayfa = tarayici.new_page()

        sayfa.goto(f"{TABAN_URL}/")
        expect(sayfa).to_have_url(f"{TABAN_URL}/giris")
        expect(sayfa.get_by_role("heading", name="Kullanıcı Girişi")).to_be_visible()

        sayfa.get_by_label("E-posta:").fill("admin@otel.com")
        sayfa.get_by_label("Şifre:").fill("admin123")
        sayfa.get_by_role("button", name="Giriş Yap").click()

        expect(sayfa.get_by_role("heading", name="Yönetici (Admin) Paneli")).to_be_visible()
        expect(sayfa.get_by_role("link", name="Çıkış")).to_be_visible()
        tarayici.close()


def test_tarayicida_formla_yeni_oda_ekleme_ve_listede_gorunmesi():
    oda_no = f"8{uuid.uuid4().int % 900 + 100}"
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        sayfa = tarayici.new_page()

        _admin_girisi_yap(sayfa)
        sayfa.get_by_role("link", name="+ Yeni Oda Ekle").click()
        expect(sayfa.get_by_role("heading", name="Yeni Oda Ekle")).to_be_visible()

        sayfa.get_by_label("Oda No:").fill(oda_no)
        sayfa.get_by_label("Oda Tipi:").select_option("Lüks Oda")
        sayfa.get_by_label("Kapasite (Kişi):").fill("3")
        sayfa.get_by_label("Gecelik Fiyat (TL):").fill("4250")
        sayfa.get_by_role("button", name="Odayı Kaydet").click()

        expect(sayfa.get_by_role("heading", name="Odalar")).to_be_visible()
        oda_satiri = sayfa.get_by_role("row").filter(has_text=oda_no)
        expect(oda_satiri).to_be_visible()
        expect(oda_satiri.get_by_text("Lüks Oda")).to_be_visible()
        expect(oda_satiri.get_by_text("4250.00 TL")).to_be_visible()
        tarayici.close()


def test_rezervasyon_olusturma_checkout_sonrasi_kat_gorevlisi_bakim_akisi():
    oda_no = f"9{uuid.uuid4().int % 900 + 100}"
    giris_tr = (date.today() + timedelta(days=3)).strftime("%d.%m.%Y")
    cikis_tr = (date.today() + timedelta(days=5)).strftime("%d.%m.%Y")

    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        sayfa = tarayici.new_page()

        _admin_girisi_yap(sayfa)
        _yeni_oda_olustur(sayfa, oda_no)

        sayfa.goto(f"{TABAN_URL}/rezervasyon-ekle")
        expect(sayfa.get_by_role("heading", name="Yeni Rezervasyon Oluştur")).to_be_visible()

        secenek_degeri = sayfa.locator(f"#oda_secimi option:has-text('Oda {oda_no}')").first.get_attribute("value")
        sayfa.get_by_label("Oda:").select_option(secenek_degeri)
        sayfa.get_by_label("Oda İletişim Telefonu:").fill("05551234567")
        sayfa.get_by_label("Giriş Tarihi:").fill(giris_tr)
        sayfa.get_by_label("Çıkış Tarihi:").fill(cikis_tr)
        sayfa.get_by_label("Kişi Sayısı:").fill("1")
        sayfa.get_by_label("TC Kimlik No (11 Hane):").fill("12345678901")
        sayfa.get_by_label("Ad:", exact=True).fill("Mehmet")
        sayfa.get_by_label("Soyad:", exact=True).fill("Kaya")
        sayfa.get_by_role("button", name="Rezervasyon Oluştur").click()

        expect(sayfa.get_by_role("heading", name="Rezervasyonlar")).to_be_visible()
        rez_satiri = sayfa.get_by_role("row").filter(has_text=oda_no)
        expect(rez_satiri).to_be_visible()
        rez_satiri.get_by_role("link", name="Detay").click()

        sayfa.get_by_role("button", name="Check-in (Giriş Yapıldı)").click()
        expect(sayfa.get_by_text("Giriş Yapıldı", exact=True)).to_be_visible()

        sayfa.get_by_role("button", name="Check-out (Çıkış Yapıldı)").click()
        expect(sayfa.get_by_text("Çıkış Yapıldı", exact=True)).to_be_visible()

        sayfa.get_by_role("link", name="Çıkış").click()
        expect(sayfa.get_by_role("heading", name="Kullanıcı Girişi")).to_be_visible()

        sayfa.get_by_label("E-posta:").fill("katgorevlisi@otel.com")
        sayfa.get_by_label("Şifre:").fill("gorevli123")
        sayfa.get_by_role("button", name="Giriş Yap").click()

        expect(sayfa.get_by_role("heading", name="Kat Görevlisi Paneli")).to_be_visible()
        bakim_satiri = sayfa.get_by_role("row").filter(has_text=oda_no)
        expect(bakim_satiri).to_be_visible()
        expect(bakim_satiri.get_by_text("Bakımda (Temizlik Gerekli)")).to_be_visible()

        bakim_satiri.get_by_role("button", name="Bakım Tamamlandı").click()
        expect(bakim_satiri).not_to_be_visible()
        tarayici.close()
