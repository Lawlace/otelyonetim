from flask import Blueprint, render_template, request, redirect, session
from db import baglan


bp_kullanici = Blueprint("kullanici", __name__)


@bp_kullanici.get("/kullanicilar")
def kullanici_listesi():
    baglanti = baglan()
    kullanicilar_db = baglanti.execute("SELECT * FROM kullanicilar ORDER BY id ASC").fetchall()
    baglanti.close()

    sayfa_veri = [dict(satir) for satir in kullanicilar_db]
    return render_template("kullanicilar.html", kullanicilar=sayfa_veri)


@bp_kullanici.route("/kullanici-ekle", methods=["GET", "POST"])
def kullanici_ekle():
    if request.method == "POST":
        ad_soyad = " ".join(request.form.get("ad_soyad", "").split())
        eposta = request.form.get("eposta", "").strip().lower()
        telefon = request.form.get("telefon", "").strip()
        sifre = request.form.get("sifre", "").strip()
        rol = request.form.get("rol", "kullanici").strip() or "kullanici"

        if rol not in ("kullanici", "admin"):
            rol = "kullanici"

        if not ad_soyad or not eposta or not telefon or not sifre:
            return render_template("kullanici_ekle.html", hata="Lütfen tüm alanları doldurun"), 400

        baglanti = baglan()
        mevcut = baglanti.execute(
            "SELECT id FROM kullanicilar WHERE eposta = ?", (eposta,)
        ).fetchone()

        if mevcut:
            baglanti.close()
            return render_template("kullanici_ekle.html", hata="Bu e-posta adresi zaten kayıtlı"), 400

        baglanti.execute(
            "INSERT INTO kullanicilar (ad_soyad, eposta, telefon, sifre, rol) VALUES (?, ?, ?, ?, ?)",
            (ad_soyad, eposta, telefon, sifre, rol),
        )
        baglanti.commit()
        baglanti.close()

        return redirect("/kullanicilar")

    return render_template("kullanici_ekle.html")


@bp_kullanici.route("/giris", methods=["GET", "POST"])
def kullanici_giris():
    if request.method == "POST":
        eposta = request.form.get("eposta", "").strip().lower()
        sifre = request.form.get("sifre", "").strip()

        if not eposta or not sifre:
            return render_template("giris.html", hata="Lütfen e-posta ve şifre girin."), 400

        baglanti = baglan()
        kullanici = baglanti.execute(
            "SELECT * FROM kullanicilar WHERE eposta = ? AND sifre = ?",
            (eposta, sifre),
        ).fetchone()
        baglanti.close()

        if kullanici is None:
            return render_template("giris.html", hata="E-posta veya şifre hatalı."), 401

        session["kullanici_id"] = kullanici["id"]
        session["kullanici_ad"] = kullanici["ad_soyad"]
        session["rol"] = kullanici["rol"]
        return render_template(
            "giris.html",
            basari=f"Giriş başarılı! Hoş geldiniz, {kullanici['ad_soyad']}.",
        )

    return render_template("giris.html")


@bp_kullanici.get("/cikis")
def kullanici_cikis():
    session.clear()
    return redirect("/giris")


@bp_kullanici.route("/sifremi-unuttum", methods=["GET", "POST"])
def sifremi_unuttum():
    if request.method == "POST":
        eposta = request.form.get("eposta", "").strip().lower()
        yeni_sifre = request.form.get("yeni_sifre", "").strip()

        if not eposta or not yeni_sifre:
            return render_template("sifremi_unuttum.html", hata="Lütfen tüm alanları doldurun."), 400

        baglanti = baglan()
        kullanici = baglanti.execute(
            "SELECT id FROM kullanicilar WHERE eposta = ?", (eposta,)
        ).fetchone()

        if kullanici is None:
            baglanti.close()
            return (
                render_template(
                    "sifremi_unuttum.html",
                    hata="Bu e-posta ile kayıtlı kullanıcı bulunamadı.",
                ),
                404,
            )

        baglanti.execute(
            "UPDATE kullanicilar SET sifre = ? WHERE eposta = ?",
            (yeni_sifre, eposta),
        )
        baglanti.commit()
        baglanti.close()
        return render_template("sifremi_unuttum.html", basari="Şifreniz başarıyla güncellendi.")

    return render_template("sifremi_unuttum.html")


@bp_kullanici.post("/kullanici-sil/<int:kullanici_id>")
def kullanici_sil(kullanici_id):
    baglanti = baglan()
    baglanti.execute("DELETE FROM kullanicilar WHERE id = ?", (kullanici_id,))
    baglanti.commit()
    baglanti.close()
    return redirect("/kullanicilar")
