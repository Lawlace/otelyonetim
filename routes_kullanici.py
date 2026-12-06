from flask import Blueprint, render_template, request, redirect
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

@bp_kullanici.route("/kullanici-ekle", methods=["GET","POST"])
def kullanici_ekle():
    if request.method == "POST":
        ad_soyad = request.form.get("ad_soyad","").strip()
        eposta = request.form.get("eposta","").strip()
        telefon = request.form.get("telefon","").strip()
        sifre = request.form.get("sifre","").strip()

        if not ad_soyad or not eposta or not telefon or not sifre:
            return render_template("kullanici_ekle.html", hata="Lütfen tüm alanları doldurun"), 400
            
        baglanti = baglan()
        mevcut = baglanti.execute("SELECT * FROM kullanicilar WHERE eposta = ?", (eposta,)).fetchone()
        

        if mevcut:
            baglanti.close()
            return render_template("kullanici_ekle.html", hata="Bu e-posta adresi zaten kayıtlı"), 400

        baglanti.execute("INSERT INTO kullanicilar (ad_soyad, eposta, telefon, sifre) VALUES (?, ?, ?, ?)", 
        (ad_soyad, eposta, telefon, sifre))
        baglanti.commit()
        baglanti.close()

        return redirect("/kullanicilar")

    return render_template("kullanici_ekle.html")

        
        

