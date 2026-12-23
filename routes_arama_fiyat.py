from datetime import datetime, date
from flask import Blueprint, render_template, request
from db import baglan


bp_arama_fiyat = Blueprint("arama_fiyat", __name__)


def konaklama_hesapla(giris_str, cikis_str, gecelik_fiyat):
    giris = datetime.strptime(giris_str, "%Y-%m-%d").date()
    cikis = datetime.strptime(cikis_str, "%Y-%m-%d").date()

    gece_sayisi = (cikis - giris).days
    if gece_sayisi <= 0:
        raise ValueError("Çıkış tarihi giriş tarihinden sonra olmalıdır.")

    if gecelik_fiyat <= 0:
        raise ValueError("Gecelik fiyat sıfırdan büyük olmalıdır.")

    toplam_fiyat = gece_sayisi * gecelik_fiyat
    indirim_uygulandi = False

    if gece_sayisi >= 7:
        toplam_fiyat = toplam_fiyat * 0.90
        indirim_uygulandi = True

    toplam_fiyat = round(toplam_fiyat, 2)

    return {
        "gece_sayisi": gece_sayisi,
        "toplam_fiyat": toplam_fiyat,
        "indirim_uygulandi": indirim_uygulandi,
    }


@bp_arama_fiyat.get("/musait-odalar")
def musait_odalar():
    giris_str = request.args.get("giris_tarihi", "").strip()
    cikis_str = request.args.get("cikis_tarihi", "").strip()
    kisi_str = request.args.get("kisi_sayisi", "1").strip()

    filtre = {
        "giris_tarihi": giris_str,
        "cikis_tarihi": cikis_str,
        "kisi_sayisi": kisi_str or "1",
    }

    try:
        kisi_sayisi = int(kisi_str) if kisi_str else 1
    except ValueError:
        return (
            render_template(
                "musait_odalar.html",
                odalar=[],
                filtre=filtre,
                arama_yapildi=False,
                hata="Kişi sayısı sayısal bir değer olmalıdır.",
            ),
            400,
        )

    if kisi_sayisi <= 0:
        return (
            render_template(
                "musait_odalar.html",
                odalar=[],
                filtre=filtre,
                arama_yapildi=False,
                hata="Kişi sayısı en az 1 olmalıdır.",
            ),
            400,
        )

    arama_yapildi = bool(giris_str or cikis_str)

    if arama_yapildi:
        if not giris_str or not cikis_str:
            return (
                render_template(
                    "musait_odalar.html",
                    odalar=[],
                    filtre=filtre,
                    arama_yapildi=False,
                    hata="Lütfen hem giriş hem çıkış tarihini seçin.",
                ),
                400,
            )

        try:
            giris_tarihi = datetime.strptime(giris_str, "%Y-%m-%d").date()
            if giris_tarihi < date.today():
                raise ValueError(
                    "Geçmiş bir tarih için müsaitlik sorgulanamaz. Lütfen bugün veya ileri bir giriş tarihi seçin."
                )
            konaklama_hesapla(giris_str, cikis_str, 100)
        except ValueError as err:
            return (
                render_template(
                    "musait_odalar.html",
                    odalar=[],
                    filtre=filtre,
                    arama_yapildi=False,
                    hata=str(err),
                ),
                400,
            )

        baglanti = baglan()
        uygun_odalar_db = baglanti.execute(
            """
            SELECT * FROM odalar o
            WHERE o.durum != 'Bakımda'
              AND o.kapasite >= ?
              AND o.id NOT IN (
                  SELECT r.oda_id FROM rezervasyonlar r
                  WHERE r.durum != 'İptal Edildi'
                    AND r.giris_tarihi < ?
                    AND r.cikis_tarihi > ?
              )
            ORDER BY o.gecelik_fiyat ASC, o.oda_no ASC
            """,
            (kisi_sayisi, cikis_str, giris_str),
        ).fetchall()
        baglanti.close()

        sonuclar = []
        for satir in uygun_odalar_db:
            oda = dict(satir)
            hesap = konaklama_hesapla(giris_str, cikis_str, oda["gecelik_fiyat"])
            oda["gece_sayisi"] = hesap["gece_sayisi"]
            oda["toplam_fiyat"] = hesap["toplam_fiyat"]
            oda["indirim_uygulandi"] = hesap["indirim_uygulandi"]
            sonuclar.append(oda)

        return render_template(
            "musait_odalar.html",
            odalar=sonuclar,
            filtre=filtre,
            arama_yapildi=True,
        )

    baglanti = baglan()
    odalar_db = baglanti.execute(
        """
        SELECT * FROM odalar
        WHERE durum = 'Müsait' AND kapasite >= ?
        ORDER BY gecelik_fiyat ASC, oda_no ASC
        """,
        (kisi_sayisi,),
    ).fetchall()
    baglanti.close()

    sonuclar = [dict(satir) for satir in odalar_db]
    return render_template(
        "musait_odalar.html",
        odalar=sonuclar,
        filtre=filtre,
        arama_yapildi=False,
    )


@bp_arama_fiyat.get("/rapor")
def otel_raporu():
    baglanti = baglan()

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

    kayitli_misafir = baglanti.execute("SELECT COUNT(*) FROM kullanicilar").fetchone()[0]

    aktif_rezervasyon = baglanti.execute(
        "SELECT COUNT(*) FROM rezervasyonlar WHERE durum != 'İptal Edildi'"
    ).fetchone()[0]
    iptal_rezervasyon = baglanti.execute(
        "SELECT COUNT(*) FROM rezervasyonlar WHERE durum = 'İptal Edildi'"
    ).fetchone()[0]

    toplam_gelir_ham = baglanti.execute(
        "SELECT COALESCE(SUM(toplam_fiyat), 0) FROM rezervasyonlar WHERE durum != 'İptal Edildi'"
    ).fetchone()[0]
    toplam_gelir = round(float(toplam_gelir_ham), 2)

    tip_dagilimi_db = baglanti.execute(
        """
        SELECT tip, COUNT(*) AS adet, ROUND(AVG(gecelik_fiyat), 2) AS ortalama_fiyat
        FROM odalar
        GROUP BY tip
        ORDER BY tip
        """
    ).fetchall()
    baglanti.close()

    if toplam_oda > 0:
        kullanilamaz_veya_dolu = toplam_oda - musait_oda
        doluluk_orani = round((kullanilamaz_veya_dolu / toplam_oda) * 100, 1)
    else:
        doluluk_orani = 0.0

    rapor = {
        "toplam_oda": toplam_oda,
        "musait_oda": musait_oda,
        "dolu_oda": dolu_oda,
        "bakimdaki_oda": bakimdaki_oda,
        "doluluk_orani": doluluk_orani,
        "kayitli_misafir": kayitli_misafir,
        "aktif_rezervasyon": aktif_rezervasyon,
        "iptal_rezervasyon": iptal_rezervasyon,
        "toplam_gelir": toplam_gelir,
    }
    tip_dagilimi = [dict(satir) for satir in tip_dagilimi_db]

    return render_template("rapor.html", rapor=rapor, tip_dagilimi=tip_dagilimi)

