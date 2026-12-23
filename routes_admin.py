from flask import Blueprint, render_template, request, redirect
from db import baglan


bp_admin = Blueprint("admin", __name__)


def _admin_verileri_getir(baglanti):
    toplam_oda = baglanti.execute("SELECT COUNT(*) FROM odalar").fetchone()[0]
    musait_oda = baglanti.execute(
        "SELECT COUNT(*) FROM odalar WHERE durum = 'Müsait'"
    ).fetchone()[0]
    dolu_oda = baglanti.execute(
        "SELECT COUNT(*) FROM odalar WHERE durum = 'Dolu'"
    ).fetchone()[0]
    bakimdaki_oda = baglanti.execute(
        "SELECT COUNT(*) FROM odalar WHERE durum = 'Bakımda'"
    ).fetchone()[0]
    aktif_rezervasyon = baglanti.execute(
        "SELECT COUNT(*) FROM rezervasyonlar WHERE durum != 'İptal Edildi'"
    ).fetchone()[0]
    toplam_gelir_ham = baglanti.execute(
        "SELECT COALESCE(SUM(toplam_fiyat), 0) FROM rezervasyonlar WHERE durum != 'İptal Edildi'"
    ).fetchone()[0]
    toplam_gelir = round(float(toplam_gelir_ham), 2)

    oda_tipleri_db = baglanti.execute(
        "SELECT * FROM oda_tipleri ORDER BY id ASC"
    ).fetchall()
    oda_tipleri = [dict(satir) for satir in oda_tipleri_db]

    ozet = {
        "toplam_oda": toplam_oda,
        "musait_oda": musait_oda,
        "dolu_oda": dolu_oda,
        "bakimdaki_oda": bakimdaki_oda,
        "aktif_rezervasyon": aktif_rezervasyon,
        "toplam_gelir": toplam_gelir,
    }
    return ozet, oda_tipleri


@bp_admin.get("/admin")
def admin_paneli():
    baglanti = baglan()
    ozet, oda_tipleri = _admin_verileri_getir(baglanti)
    baglanti.close()
    return render_template("admin.html", ozet=ozet, oda_tipleri=oda_tipleri)


@bp_admin.post("/admin/oda-tipi-ekle")
def oda_tipi_ekle():
    ad = " ".join(request.form.get("ad", "").split())
    kapasite_str = request.form.get("varsayilan_kapasite", "2").strip() or "2"
    aciklama = request.form.get("aciklama", "").strip()

    baglanti = baglan()

    if not ad:
        ozet, oda_tipleri = _admin_verileri_getir(baglanti)
        baglanti.close()
        return (
            render_template(
                "admin.html",
                ozet=ozet,
                oda_tipleri=oda_tipleri,
                hata="Oda tipi adı boş bırakılamaz.",
            ),
            400,
        )

    try:
        varsayilan_kapasite = int(kapasite_str)
    except ValueError:
        ozet, oda_tipleri = _admin_verileri_getir(baglanti)
        baglanti.close()
        return (
            render_template(
                "admin.html",
                ozet=ozet,
                oda_tipleri=oda_tipleri,
                hata="Varsayılan kapasite sayısal bir değer olmalıdır.",
            ),
            400,
        )

    if varsayilan_kapasite <= 0:
        ozet, oda_tipleri = _admin_verileri_getir(baglanti)
        baglanti.close()
        return (
            render_template(
                "admin.html",
                ozet=ozet,
                oda_tipleri=oda_tipleri,
                hata="Varsayılan kapasite en az 1 olmalıdır.",
            ),
            400,
        )

    mevcut = baglanti.execute(
        "SELECT id FROM oda_tipleri WHERE LOWER(ad) = LOWER(?)",
        (ad,),
    ).fetchone()

    if mevcut is not None:
        ozet, oda_tipleri = _admin_verileri_getir(baglanti)
        baglanti.close()
        return (
            render_template(
                "admin.html",
                ozet=ozet,
                oda_tipleri=oda_tipleri,
                hata="Bu oda tipi zaten kayıtlı.",
            ),
            400,
        )

    baglanti.execute(
        "INSERT INTO oda_tipleri (ad, varsayilan_kapasite, aciklama) VALUES (?, ?, ?)",
        (ad, varsayilan_kapasite, aciklama),
    )
    baglanti.commit()
    baglanti.close()
    return redirect("/admin")


@bp_admin.post("/admin/oda-tipi-sil/<int:tip_id>")
def oda_tipi_sil(tip_id):
    baglanti = baglan()
    tip_kaydi = baglanti.execute(
        "SELECT id, ad FROM oda_tipleri WHERE id = ?",
        (tip_id,),
    ).fetchone()

    if tip_kaydi is None:
        baglanti.close()
        return redirect("/admin")

    kullanan_oda_sayisi = baglanti.execute(
        """
        SELECT COUNT(*)
        FROM odalar o
        JOIN oda_tipleri ot ON o.tip = ot.ad
        WHERE ot.id = ?
        """,
        (tip_id,),
    ).fetchone()[0]

    if kullanan_oda_sayisi > 0:
        ozet, oda_tipleri = _admin_verileri_getir(baglanti)
        baglanti.close()
        return (
            render_template(
                "admin.html",
                ozet=ozet,
                oda_tipleri=oda_tipleri,
                hata=f'"{tip_kaydi["ad"]}" oda tipi {kullanan_oda_sayisi} odada kullanımda olduğu için silinemez.',
            ),
            400,
        )

    baglanti.execute("DELETE FROM oda_tipleri WHERE id = ?", (tip_id,))
    baglanti.commit()
    baglanti.close()
    return redirect("/admin")
