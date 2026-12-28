from flask import Blueprint, redirect, render_template, request, session

from db import baglan

bp_kullanici = Blueprint("kullanici", __name__)

GECERLI_ROLLER = ("kullanici", "resepsiyon", "kat_gorevlisi", "admin")


@bp_kullanici.get("/kullanicilar")
def kullanici_listesi():
    baglanti = baglan()
    kullanicilar_db = baglanti.execute("SELECT * FROM kullanicilar ORDER BY id ASC").fetchall()
    baglanti.close()

    sayfa_veri = [dict(satir) for satir in kullanicilar_db]
    return render_template("kullanicilar.html", kullanicilar=sayfa_veri)


@bp_kullanici.route("/kullanici-ekle", methods=["GET", "POST"])
def kullanici_ekle():
    if request.method != "POST":
        return render_template("kullanici_ekle.html")

    ad_soyad = " ".join(request.form.get("ad_soyad", "").split())
    eposta = request.form.get("eposta", "").strip().lower()
    telefon = request.form.get("telefon", "").strip()
    sifre = request.form.get("sifre", "").strip()
    rol = request.form.get("rol", "kullanici").strip() or "kullanici"

    if rol not in GECERLI_ROLLER:
        rol = "kullanici"

    if not all((ad_soyad, eposta, telefon, sifre)):
        return (
            render_template("kullanici_ekle.html", hata="Lütfen tüm alanları doldurun"),
            400,
        )

    baglanti = baglan()
    mevcut = baglanti.execute("SELECT id FROM kullanicilar WHERE eposta = ?", (eposta,)).fetchone()

    if mevcut:
        baglanti.close()
        return (
            render_template(
                "kullanici_ekle.html",
                hata="Bu e-posta adresi zaten kayıtlı",
            ),
            400,
        )

    baglanti.execute(
        "INSERT INTO kullanicilar (ad_soyad, eposta, telefon, sifre, rol) VALUES (?, ?, ?, ?, ?)",
        (ad_soyad, eposta, telefon, sifre, rol),
    )
    baglanti.commit()
    baglanti.close()

    return redirect("/kullanicilar")


@bp_kullanici.route("/giris", methods=["GET", "POST"])
def kullanici_giris():
    if request.method != "POST":
        return render_template("giris.html")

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
    if kullanici["rol"] == "admin":
        return redirect("/admin")
    if kullanici["rol"] == "kat_gorevlisi":
        return redirect("/kat-gorevlisi")
    return redirect("/")


@bp_kullanici.get("/cikis")
def kullanici_cikis():
    session.clear()
    return redirect("/giris")


@bp_kullanici.post("/kullanici-sil/<int:kullanici_id>")
def kullanici_sil(kullanici_id):
    baglanti = baglan()
    baglanti.execute("DELETE FROM kullanicilar WHERE id = ?", (kullanici_id,))
    baglanti.commit()
    baglanti.close()
    return redirect("/kullanicilar")
