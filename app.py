import os

from flask import (
    Flask,
    redirect,
    render_template,
    render_template_string,
    request,
    session,
)

from db import init_db
from routes_admin import bp_admin
from routes_arama_fiyat import bp_arama_fiyat
from routes_kullanici import bp_kullanici
from routes_oda import bp_oda
from routes_rezervasyon import bp_rezervasyon

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "varsayilan-gelistirme-anahtari")
app.json.ensure_ascii = False
app.json.sort_keys = False
app.config["DATABASE"] = "/home/otel.db" if os.environ.get("WEBSITE_SITE_NAME") and os.path.isdir("/home") else "otel.db"

init_db(app.config["DATABASE"])

app.register_blueprint(bp_kullanici)
app.register_blueprint(bp_oda)
app.register_blueprint(bp_arama_fiyat)
app.register_blueprint(bp_rezervasyon)
app.register_blueprint(bp_admin)

ACIK_YOLLAR = ("/giris", "/cikis")
ADMIN_TAM_YOLLAR = ("/admin", "/kullanicilar", "/kullanici-ekle", "/oda-ekle", "/rapor")
ADMIN_ONEK_YOLLAR = (
    "/admin/",
    "/kullanici-sil/",
    "/oda-guncelle/",
    "/oda-sil/",
)
GOREVLI_ONEK_YOLLAR = ("/oda-bakim-tamamla/", "/oda-durum/")
YETKISIZ_SABLONU = (
    '{% extends "base.html" %}{% block icerik %}'
    "<h1>Erişim Engellendi</h1>"
    '<div class="uyari uyari-hata"><strong>{{ mesaj }}</strong></div>'
    '<p><a class="buton" href="{{ donus_adres }}">{{ donus_metin }}</a></p>'
    "{% endblock %}"
)


def _yetkisiz_yaniti(mesaj):
    gorevli_mi = session.get("rol") == "kat_gorevlisi"
    donus_adres = "/kat-gorevlisi" if gorevli_mi else "/"
    donus_metin = "Kat Görevlisi Paneline Dön" if gorevli_mi else "Ana Sayfaya Dön"
    return (
        render_template_string(
            YETKISIZ_SABLONU,
            mesaj=mesaj,
            donus_adres=donus_adres,
            donus_metin=donus_metin,
        ),
        403,
    )


def _gorevli_izinli_mi(yol):
    return yol == "/kat-gorevlisi" or yol.startswith(GOREVLI_ONEK_YOLLAR)


def _personel_yetki_kontrolu(yol, rol):
    if (yol in ADMIN_TAM_YOLLAR or yol.startswith(ADMIN_ONEK_YOLLAR)) and rol != "admin":
        return _yetkisiz_yaniti("Bu sayfaya erişim yetkiniz yok. Yalnızca yöneticiler erişebilir.")

    if yol == "/kat-gorevlisi" and rol != "admin":
        return _yetkisiz_yaniti("Bu sayfaya erişim yetkiniz yok. Yalnızca yönetici ve kat görevlisi erişebilir.")

    if yol.startswith("/oda-durum/") and rol not in ("admin", "resepsiyon"):
        return _yetkisiz_yaniti("Bu sayfaya erişim yetkiniz yok. Yalnızca yetkili personel erişebilir.")

    if yol.startswith("/oda-bakim-talebi/") and rol not in ("admin", "resepsiyon"):
        return _yetkisiz_yaniti(
            "Bu işlem için yetkiniz yok. Bakım talebi yalnızca resepsiyon veya yönetici tarafından oluşturulabilir."
        )

    if yol.startswith("/oda-bakim-tamamla/") and rol != "admin":
        return _yetkisiz_yaniti(
            "Bu işlem için yetkiniz yok. Bakım tamamlama işlemi yalnızca kat görevlisi veya yönetici tarafından yapılabilir."
        )

    return None


@app.before_request
def oturum_ve_yetki_kontrolu():
    yol = request.path
    if yol in ACIK_YOLLAR or yol.startswith("/static/"):
        return None

    if "kullanici_id" not in session:
        return redirect("/giris")

    rol = session.get("rol")
    if rol == "kat_gorevlisi":
        if not _gorevli_izinli_mi(yol):
            return _yetkisiz_yaniti("Bu sayfaya erişim yetkiniz yok. Kat görevlisi yalnızca kendi bakım paneline erişebilir.")
        return None

    return _personel_yetki_kontrolu(yol, rol)


@app.get("/")
def ana_sayfa():
    return render_template("anasayfa.html")


@app.get("/hakkinda")
def hakkinda():
    return render_template("hakkinda.html")


if __name__ == "__main__":
    init_db(app.config["DATABASE"])
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port)
