from flask import Blueprint, render_template, request, redirect, session
from db import baglan


bp_oda = Blueprint("oda", __name__)

VARSAYILAN_ODA_TIPLERI = ("Standart Oda", "Aile Odası", "Lüks Oda")
ODA_DURUMLARI = ("Müsait", "Dolu", "Bakımda")


def _oda_tiplerini_getir(baglanti):
    tablo = baglanti.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='oda_tipleri'"
    ).fetchone()
    if tablo:
        kayitlar = baglanti.execute("SELECT ad FROM oda_tipleri ORDER BY id").fetchall()
        if kayitlar:
            return [satir["ad"] for satir in kayitlar]
    return list(VARSAYILAN_ODA_TIPLERI)


def _oda_form_dogrula(form, gecerli_tipler):
    oda_no = form.get("oda_no", "").strip()
    tip = form.get("tip", "").strip()
    kapasite_str = form.get("kapasite", "").strip()
    fiyat_str = form.get("gecelik_fiyat", "").strip()

    if not oda_no or not tip or not kapasite_str or not fiyat_str:
        return None, "Lütfen tüm alanları doldurun."

    if tip not in gecerli_tipler:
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
    baglanti = baglan()
    oda_tipleri = _oda_tiplerini_getir(baglanti)

    if request.method == "POST":
        veri, hata = _oda_form_dogrula(request.form, oda_tipleri)
        if hata:
            baglanti.close()
            return (
                render_template("oda_ekle.html", oda_tipleri=oda_tipleri, hata=hata),
                400,
            )

        mevcut = baglanti.execute(
            "SELECT id FROM odalar WHERE oda_no = ?", (veri["oda_no"],)
        ).fetchone()
        if mevcut:
            baglanti.close()
            return (
                render_template(
                    "oda_ekle.html",
                    oda_tipleri=oda_tipleri,
                    hata="Bu oda numarası zaten kayıtlı.",
                ),
                400,
            )

        baglanti.execute(
            "INSERT INTO odalar (oda_no, tip, kapasite, gecelik_fiyat, durum) VALUES (?, ?, ?, ?, 'Müsait')",
            (veri["oda_no"], veri["tip"], veri["kapasite"], veri["gecelik_fiyat"]),
        )
        baglanti.commit()
        baglanti.close()
        return redirect("/odalar")

    baglanti.close()
    return render_template("oda_ekle.html", oda_tipleri=oda_tipleri)


@bp_oda.route("/oda-guncelle/<int:oda_id>", methods=["GET", "POST"])
def oda_guncelle(oda_id):
    baglanti = baglan()
    oda = baglanti.execute("SELECT * FROM odalar WHERE id = ?", (oda_id,)).fetchone()
    if oda is None:
        baglanti.close()
        return "Oda bulunamadı.", 404

    oda_tipleri = _oda_tiplerini_getir(baglanti)
    if oda["tip"] not in oda_tipleri:
        oda_tipleri.append(oda["tip"])

    if request.method == "POST":
        veri, hata = _oda_form_dogrula(request.form, oda_tipleri)
        durum = request.form.get("durum", oda["durum"]).strip()
        if not hata and durum not in ODA_DURUMLARI:
            hata = "Geçersiz oda durumu seçildi."

        if hata:
            baglanti.close()
            return (
                render_template(
                    "oda_guncelle.html",
                    oda=oda,
                    oda_tipleri=oda_tipleri,
                    hata=hata,
                ),
                400,
            )

        cakisan = baglanti.execute(
            "SELECT id FROM odalar WHERE oda_no = ? AND id != ?",
            (veri["oda_no"], oda_id),
        ).fetchone()
        if cakisan:
            baglanti.close()
            return (
                render_template(
                    "oda_guncelle.html",
                    oda=oda,
                    oda_tipleri=oda_tipleri,
                    hata="Bu oda numarası başka bir odada kullanılıyor.",
                ),
                400,
            )

        baglanti.execute(
            "UPDATE odalar SET oda_no = ?, tip = ?, kapasite = ?, gecelik_fiyat = ?, durum = ? WHERE id = ?",
            (
                veri["oda_no"],
                veri["tip"],
                veri["kapasite"],
                veri["gecelik_fiyat"],
                durum,
                oda_id,
            ),
        )
        baglanti.commit()
        baglanti.close()
        return redirect("/odalar")

    baglanti.close()
    return render_template("oda_guncelle.html", oda=oda, oda_tipleri=oda_tipleri)


@bp_oda.get("/kat-gorevlisi")
def kat_gorevlisi_paneli():
    baglanti = baglan()
    odalar_db = baglanti.execute("SELECT * FROM odalar ORDER BY oda_no").fetchall()
    baglanti.close()

    tum_odalar = [dict(satir) for satir in odalar_db]
    bakim_gereken_odalar = [
        o for o in tum_odalar if o["durum"] == "Bakımda" or o.get("bakim_talebi", 0) == 1
    ]
    musait_odalar = [o for o in tum_odalar if o["durum"] == "Müsait"]
    dolu_odalar = [o for o in tum_odalar if o["durum"] == "Dolu"]

    ozet = {
        "toplam_oda": len(tum_odalar),
        "bakim_gereken": len(bakim_gereken_odalar),
        "musait": len(musait_odalar),
        "dolu": len(dolu_odalar),
    }
    return render_template(
        "kat_gorevlisi.html",
        ozet=ozet,
        bakim_gereken_odalar=bakim_gereken_odalar,
        musait_odalar=musait_odalar,
        dolu_odalar=dolu_odalar,
    )


@bp_oda.post("/oda-bakim-talebi/<int:oda_id>")
def oda_bakim_talebi_olustur(oda_id):
    baglanti = baglan()
    oda = baglanti.execute(
        "SELECT id, durum FROM odalar WHERE id = ?", (oda_id,)
    ).fetchone()
    if oda is None:
        baglanti.close()
        return "Oda bulunamadı.", 404

    if oda["durum"] != "Dolu":
        baglanti.close()
        return "Yalnızca dolu odalar için bakım talebi oluşturulabilir.", 400

    baglanti.execute(
        "UPDATE odalar SET bakim_talebi = 1 WHERE id = ?",
        (oda_id,),
    )
    baglanti.commit()
    baglanti.close()
    return redirect("/odalar")


@bp_oda.post("/oda-bakim-tamamla/<int:oda_id>")
def oda_bakim_talebi_tamamla(oda_id):
    hedef = request.form.get("hedef", "/kat-gorevlisi").strip()
    if hedef not in ("/odalar", "/kat-gorevlisi"):
        hedef = "/kat-gorevlisi"

    baglanti = baglan()
    oda = baglanti.execute(
        "SELECT id, durum, bakim_talebi FROM odalar WHERE id = ?", (oda_id,)
    ).fetchone()
    if oda is None:
        baglanti.close()
        return redirect(hedef)

    if oda["durum"] == "Bakımda":
        baglanti.execute(
            "UPDATE odalar SET durum = 'Müsait', bakim_talebi = 0 WHERE id = ?",
            (oda_id,),
        )
    else:
        baglanti.execute(
            "UPDATE odalar SET bakim_talebi = 0 WHERE id = ?",
            (oda_id,),
        )
    baglanti.commit()
    baglanti.close()
    return redirect(hedef)


@bp_oda.post("/oda-durum/<int:oda_id>")
def oda_durum_degistir(oda_id):
    hedef = request.form.get("hedef", "/odalar").strip()
    if hedef not in ("/odalar", "/kat-gorevlisi"):
        hedef = "/odalar"

    rol = session.get("rol")
    secilen_durum = request.form.get("durum", "").strip()

    baglanti = baglan()
    oda = baglanti.execute(
        "SELECT durum, bakim_talebi FROM odalar WHERE id = ?", (oda_id,)
    ).fetchone()
    if oda is None:
        baglanti.close()
        return redirect(hedef)

    if rol == "kat_gorevlisi":
        if oda["durum"] == "Dolu" or secilen_durum == "Dolu":
            baglanti.close()
            return "Kat görevlisi dolu odalar üzerinde işlem yapamaz ve odayı dolu durumuna getiremez.", 403

        if secilen_durum in ("Müsait", "Bakımda"):
            yeni_durum = secilen_durum
        else:
            yeni_durum = "Bakımda" if oda["durum"] == "Müsait" else "Müsait"
    elif rol == "resepsiyon":
        if oda["durum"] != "Dolu" or secilen_durum not in ("", "Müsait", "Bakımda"):
            baglanti.close()
            return "Resepsiyon görevlisi yalnızca dolu odaların çıkış işlemini yapabilir.", 403
        yeni_durum = "Bakımda"
    else:
        if oda["durum"] == "Dolu" and secilen_durum in ("", "Müsait"):
            yeni_durum = "Bakımda"
        elif secilen_durum in ODA_DURUMLARI:
            yeni_durum = secilen_durum
        else:
            yeni_durum = "Bakımda" if oda["durum"] == "Müsait" else "Müsait"

    if oda["durum"] == "Dolu" and yeni_durum == "Bakımda":
        baglanti.execute(
            "UPDATE rezervasyonlar SET durum = 'Çıkış Yapıldı' WHERE oda_id = ? AND durum = 'Giriş Yapıldı'",
            (oda_id,),
        )

    yeni_bakim_talebi = 1 if yeni_durum == "Bakımda" else (0 if yeni_durum == "Müsait" else oda["bakim_talebi"])
    baglanti.execute(
        "UPDATE odalar SET durum = ?, bakim_talebi = ? WHERE id = ?",
        (yeni_durum, yeni_bakim_talebi, oda_id),
    )
    baglanti.commit()
    baglanti.close()
    return redirect(hedef)


@bp_oda.post("/oda-sil/<int:oda_id>")
def oda_sil(oda_id):
    baglanti = baglan()
    oda = baglanti.execute(
        "SELECT id, oda_no, durum FROM odalar WHERE id = ?",
        (oda_id,),
    ).fetchone()

    if oda is None:
        baglanti.close()
        return redirect("/odalar")

    if oda["durum"] == "Dolu":
        odalar = baglanti.execute("SELECT * FROM odalar ORDER BY oda_no").fetchall()
        baglanti.close()
        return (
            render_template(
                "odalar.html",
                odalar=odalar,
                hata="Dolu odalar silinemez.",
            ),
            400,
        )

    baglanti.execute("DELETE FROM odalar WHERE id = ?", (oda_id,))
    baglanti.commit()
    baglanti.close()
    return redirect("/odalar")
