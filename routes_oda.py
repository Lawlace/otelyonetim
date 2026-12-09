from flask import Blueprint, render_template, request, redirect
from db import baglan

# Ugur - Asama 1 (ugur/feature-oda)
# Sayfalar: /odalar, /oda-ekle, /oda-guncelle/<id>
bp_oda = Blueprint("oda", __name__)


@bp_oda.get("/odalar")
def oda_listesi():
    baglanti = baglan()
    odalar = baglanti.execute("SELECT * FROM odalar ORDER BY oda_no").fetchall()
    baglanti.close()
    return render_template("odalar.html", odalar=odalar)
