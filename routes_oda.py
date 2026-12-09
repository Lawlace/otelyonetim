from flask import Blueprint, render_template, request, redirect
from db import baglan

# Ugur - Asama 1 (ugur/feature-oda)
# Sayfalar: /odalar, /oda-ekle, /oda-guncelle/<id>
bp_oda = Blueprint("oda", __name__)


ODA_TIPLERI = ("Standart", "Lüks", "Suit")
ODA_DURUMLARI = ("Müsait", "Bakımda")


def _oda_form_dogrula(form):
    """Oda ekleme ve güncelleme formlarındaki ortak alanları doğrular."""
    oda_no = form.get("oda_no", "").strip()
    tip = form.get("tip", "").strip()
    kapasite_str = form.get("kapasite", "").strip()
    fiyat_str = form.get("gecelik_fiyat", "").strip()

    if not oda_no or not tip or not kapasite_str or not fiyat_str:
        return None, "Lütfen tüm alanları doldurun."

    if tip not in ODA_TIPLERI:
        return None, "Geçersiz oda tipi seçildi."

    try:
        kapasite = int(kapasite_str)
        gecelik_fiyat = float(fiyat_str)
    except ValueError:
        return None, "Kapasite ve gecelik fiyat sayısal olmalıdır."

    if kapasite <= 0 or gecelik_fiyat <= 0:
        return None, "Kapasite ve gecelik fiyat 0'dan büyük olmalıdır."

    return {
        "oda_no": oda_no,
        "tip": tip,
        "kapasite": kapasite,
        "gecelik_fiyat": gecelik_fiyat,
    }, None


@bp_oda.get("/odalar")
def oda_listesi():
    baglanti = baglan()
    odalar = baglanti.execute("SELECT * FROM odalar ORDER BY oda_no").fetchall()
    baglanti.close()
    return render_template("odalar.html", odalar=odalar)


@bp_oda.route("/oda-ekle", methods=["GET", "POST"])
def oda_ekle():
    if request.method == "POST":
        veri, hata = _oda_form_dogrula(request.form)
        if hata:
            return render_template("oda_ekle.html", hata=hata), 400

        baglanti = baglan()
        mevcut = baglanti.execute(
            "SELECT id FROM odalar WHERE oda_no = ?", (veri["oda_no"],)
        ).fetchone()
        if mevcut:
            baglanti.close()
            return (
                render_template("oda_ekle.html", hata="Bu oda numarası zaten kayıtlı."),
                400,
            )

        baglanti.execute(
            "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, 'Müsait')",
            (veri["oda_no"], veri["tip"], veri["kapasite"], veri["gecelik_fiyat"]),
        )
        baglanti.commit()
        baglanti.close()
        return redirect("/odalar")

    return render_template("oda_ekle.html")
