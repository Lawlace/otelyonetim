from flask import Blueprint, render_template
from db import baglan


bp_kullanici = Blueprint("kullanici", __name__)

@bp_kullanici.get("/kullanicilar")
def kullanici_listesi():
    baglanti = baglan()
    kullanicilar_db = baglanti.execute("SELECT * FROM kullanicilar").fetchall()
    baglanti.close()

    sayfa_veri = []
    for satir in kullanicilar_db:
        sayfa_veri.append(dict(satir))

    return render_template("kullanicilar.html",kullanicilar = sayfa_veri)

