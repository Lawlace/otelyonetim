import os
from flask import Flask, render_template, render_template_string, request, redirect, session
from db import init_db
from routes_kullanici import bp_kullanici
from routes_oda import bp_oda
from routes_arama_fiyat import bp_arama_fiyat
from routes_rezervasyon import bp_rezervasyon
from routes_admin import bp_admin

app = Flask(__name__)
app.secret_key = "otel-anahtar"
app.json.ensure_ascii = False
app.config["DATABASE"] = "otel.db"

init_db(app.config["DATABASE"])

app.register_blueprint(bp_kullanici)
app.register_blueprint(bp_oda)
app.register_blueprint(bp_arama_fiyat)
app.register_blueprint(bp_rezervasyon)
app.register_blueprint(bp_admin)

ACIK_YOLLAR = ("/giris", "/cikis", "/sifremi-unuttum")
ADMIN_TAM_YOLLAR = ("/admin", "/kullanicilar", "/kullanici-ekle", "/oda-ekle", "/rapor")
ADMIN_ONEK_YOLLAR = (
    "/admin/",
    "/kullanici-sil/",
    "/oda-guncelle/",
    "/oda-sil/",
    "/oda-durum/",
)


@app.before_request
def oturum_ve_yetki_kontrolu():
    yol = request.path
    if yol in ACIK_YOLLAR or yol.startswith("/static/"):
        return None

    if "kullanici_id" not in session:
        return redirect("/giris")

    if yol in ADMIN_TAM_YOLLAR or yol.startswith(ADMIN_ONEK_YOLLAR):
        if session.get("rol") != "admin":
            return (
                render_template_string(
                    '{% extends "base.html" %}{% block icerik %}'
                    "<h1>Erişim Engellendi</h1>"
                    '<div class="uyari uyari-hata"><strong>Bu sayfaya erişim yetkiniz yok. Yalnızca yöneticiler erişebilir.</strong></div>'
                    '<p><a class="buton" href="/">Ana Sayfaya Dön</a></p>'
                    "{% endblock %}"
                ),
                403,
            )

    return None


@app.get("/")
def ana_sayfa():
    return render_template("anasayfa.html")


@app.get("/hakkinda")
def hakkinda():
    return render_template("hakkinda.html")


if __name__ == "__main__":
    init_db(app.config["DATABASE"])
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
