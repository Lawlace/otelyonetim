import re
from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, session
from db import baglan


bp_rezervasyon = Blueprint("rezervasyon", __name__)


def _rezervasyon_semasi_hazirla(baglanti):
    sutunlar = [
        satir["name"]
        for satir in baglanti.execute("PRAGMA table_info(rezervasyonlar)").fetchall()
    ]
    if "telefon" not in sutunlar:
        baglanti.execute(
            "ALTER TABLE rezervasyonlar ADD COLUMN telefon TEXT NOT NULL DEFAULT ''"
        )
    baglanti.execute(
        """
        CREATE TABLE IF NOT EXISTS rezervasyon_misafirleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rezervasyon_id INTEGER NOT NULL,
            tc_no TEXT NOT NULL,
            ad TEXT NOT NULL,
            soyad TEXT NOT NULL
        )
        """
    )
    baglanti.commit()


def _telefon_dogrula(telefon_raw):
    temiz = re.sub(r"[\s\-\(\)]", "", telefon_raw.strip())
    if not temiz.isdigit() or len(temiz) not in (10, 11):
        return None, "İletişim telefonu sadece rakamlardan oluşmalı ve 10-11 hane olmalıdır."
    return temiz, None


def _misafirleri_dogrula(form, kisi_sayisi):
    tc_list = form.getlist("tc_no")
    ad_list = form.getlist("ad")
    soyad_list = form.getlist("soyad")

    if len(tc_list) != kisi_sayisi or len(ad_list) != kisi_sayisi or len(soyad_list) != kisi_sayisi:
        return None, f"{kisi_sayisi} misafir için tüm kimlik ve ad-soyad alanları doldurulmalıdır."

    misafirler = []
    for i in range(kisi_sayisi):
        tc = tc_list[i].strip()
        ad = " ".join(ad_list[i].split())
        soyad = " ".join(soyad_list[i].split())

        if len(tc) != 11 or not tc.isdigit() or tc.startswith("0"):
            return None, f"{i + 1}. misafirin TC Kimlik Numarası 11 haneli rakam olmalı ve 0 ile başlamamalıdır."
        if len(ad) < 2 or len(soyad) < 2:
            return None, f"{i + 1}. misafirin ad ve soyadı en az 2 karakter olmalıdır."

        misafirler.append((tc, ad, soyad))

    return misafirler, None


@bp_rezervasyon.get("/rezervasyonlar")
def rezervasyon_listesi():
    baglanti = baglan()
    _rezervasyon_semasi_hazirla(baglanti)
    rezervasyonlar = baglanti.execute(
        """
        SELECT
            r.id,
            r.giris_tarihi,
            r.cikis_tarihi,
            r.kisi_sayisi,
            r.toplam_fiyat,
            r.telefon,
            r.durum,
            COALESCE(
                (
                    SELECT GROUP_CONCAT(ad || ' ' || soyad, ', ')
                    FROM (
                        SELECT ad, soyad
                        FROM rezervasyon_misafirleri
                        WHERE rezervasyon_id = r.id
                        ORDER BY id
                    )
                ),
                k.ad_soyad,
                '-'
            ) AS misafir_ad,
            o.oda_no,
            o.tip AS oda_tip
        FROM rezervasyonlar r
        LEFT JOIN kullanicilar k ON r.kullanici_id = k.id
        JOIN odalar o ON r.oda_id = o.id
        ORDER BY r.id DESC
        """
    ).fetchall()
    baglanti.close()
    return render_template("rezervasyonlar.html", rezervasyonlar=rezervasyonlar)


def _odalar_seceneklerini_getir(baglanti):
    return baglanti.execute(
        "SELECT id, oda_no, tip, kapasite, gecelik_fiyat, durum FROM odalar ORDER BY oda_no"
    ).fetchall()


def _hata_yaniti(baglanti, odalar, mesaj):
    baglanti.close()
    return (
        render_template(
            "rezervasyon_ekle.html",
            odalar=odalar,
            hata=mesaj,
        ),
        400,
    )


@bp_rezervasyon.route("/rezervasyon-ekle", methods=["GET", "POST"])
def rezervasyon_ekle():
    baglanti = baglan()
    _rezervasyon_semasi_hazirla(baglanti)
    odalar = _odalar_seceneklerini_getir(baglanti)

    if request.method == "POST":
        oturum_kullanici_id = session.get("kullanici_id")
        oda_id_str = request.form.get("oda_id", "").strip()
        giris_str = request.form.get("giris_tarihi", "").strip()
        cikis_str = request.form.get("cikis_tarihi", "").strip()
        kisi_str = request.form.get("kisi_sayisi", "").strip()
        telefon_raw = request.form.get("telefon", "")

        if not oturum_kullanici_id:
            return _hata_yaniti(
                baglanti, odalar, "Aktif kullanıcı oturumu bulunamadı. Lütfen tekrar giriş yapın."
            )

        if (
            not oda_id_str
            or not giris_str
            or not cikis_str
            or not kisi_str
            or not telefon_raw.strip()
        ):
            return _hata_yaniti(
                baglanti, odalar, "Lütfen tüm alanları doldurun."
            )

        telefon, tel_hata = _telefon_dogrula(telefon_raw)
        if tel_hata:
            return _hata_yaniti(baglanti, odalar, tel_hata)

        try:
            kullanici_id = int(oturum_kullanici_id)
            oda_id = int(oda_id_str)
            kisi_sayisi = int(kisi_str)
            giris_tarihi = datetime.strptime(giris_str, "%Y-%m-%d").date()
            cikis_tarihi = datetime.strptime(cikis_str, "%Y-%m-%d").date()
        except ValueError:
            return _hata_yaniti(
                baglanti,
                odalar,
                "Geçersiz tarih veya sayısal değer girdiniz.",
            )

        if giris_tarihi < date.today():
            return _hata_yaniti(
                baglanti,
                odalar,
                "Geçmiş bir tarihe rezervasyon yapılamaz. Lütfen bugün veya ileri bir giriş tarihi seçin.",
            )

        gece_sayisi = (cikis_tarihi - giris_tarihi).days
        if gece_sayisi <= 0:
            return _hata_yaniti(
                baglanti,
                odalar,
                "Çıkış tarihi giriş tarihinden sonraki bir gün olmalıdır.",
            )

        if kisi_sayisi <= 0:
            return _hata_yaniti(
                baglanti, odalar, "Kişi sayısı en az 1 olmalıdır."
            )

        kullanici = baglanti.execute(
            "SELECT id FROM kullanicilar WHERE id = ?", (kullanici_id,)
        ).fetchone()
        oda = baglanti.execute(
            "SELECT * FROM odalar WHERE id = ?", (oda_id,)
        ).fetchone()

        if kullanici is None:
            return _hata_yaniti(
                baglanti,
                odalar,
                "Açık oturumdaki kullanıcı hesabı bulunamadı. Lütfen tekrar giriş yapın.",
            )

        if oda is None:
            return _hata_yaniti(
                baglanti,
                odalar,
                "Seçilen oda bulunamadı.",
            )

        if oda["durum"] == "Bakımda":
            return _hata_yaniti(
                baglanti,
                odalar,
                "Bakımda olan odaya rezervasyon oluşturulamaz.",
            )

        if kisi_sayisi > oda["kapasite"]:
            return _hata_yaniti(
                baglanti,
                odalar,
                f"Kişi sayısı oda kapasitesini ({oda['kapasite']} kişi) aşamaz.",
            )

        misafirler, misafir_hata = _misafirleri_dogrula(request.form, kisi_sayisi)
        if misafir_hata:
            return _hata_yaniti(baglanti, odalar, misafir_hata)

        cakisan = baglanti.execute(
            """
            SELECT id FROM rezervasyonlar
            WHERE oda_id = ?
              AND durum != 'İptal Edildi'
              AND giris_tarihi < ?
              AND cikis_tarihi > ?
            """,
            (oda_id, cikis_str, giris_str),
        ).fetchone()
        if cakisan:
            return _hata_yaniti(
                baglanti,
                odalar,
                "Seçilen tarih aralığında bu oda zaten rezerve edilmiş.",
            )

        toplam_fiyat = gece_sayisi * oda["gecelik_fiyat"]
        if gece_sayisi >= 7:
            toplam_fiyat = round(toplam_fiyat * 0.9, 2)

        imlec = baglanti.execute(
            """
            INSERT INTO rezervasyonlar
                (kullanici_id, oda_id, giris_tarihi, cikis_tarihi, kisi_sayisi, toplam_fiyat, telefon, durum)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Onaylandı')
            """,
            (
                kullanici_id,
                oda_id,
                giris_str,
                cikis_str,
                kisi_sayisi,
                toplam_fiyat,
                telefon,
            ),
        )
        rez_id = imlec.lastrowid
        for tc, ad, soyad in misafirler:
            baglanti.execute(
                """
                INSERT INTO rezervasyon_misafirleri (rezervasyon_id, tc_no, ad, soyad)
                VALUES (?, ?, ?, ?)
                """,
                (rez_id, tc, ad, soyad),
            )

        baglanti.commit()
        baglanti.close()
        return redirect("/rezervasyonlar")

    baglanti.close()
    return render_template("rezervasyon_ekle.html", odalar=odalar)


@bp_rezervasyon.get("/rezervasyon/<int:rez_id>")
def rezervasyon_detay(rez_id):
    baglanti = baglan()
    _rezervasyon_semasi_hazirla(baglanti)
    rezervasyon = baglanti.execute(
        """
        SELECT
            r.*,
            k.ad_soyad AS misafir_ad,
            k.eposta AS misafir_eposta,
            k.telefon AS misafir_telefon,
            o.oda_no,
            o.tip AS oda_tip,
            o.kapasite AS oda_kapasite,
            o.gecelik_fiyat
        FROM rezervasyonlar r
        JOIN kullanicilar k ON r.kullanici_id = k.id
        JOIN odalar o ON r.oda_id = o.id
        WHERE r.id = ?
        """,
        (rez_id,),
    ).fetchone()

    if rezervasyon is None:
        baglanti.close()
        return "Rezervasyon bulunamadı.", 404

    misafirler = baglanti.execute(
        "SELECT tc_no, ad, soyad FROM rezervasyon_misafirleri WHERE rezervasyon_id = ? ORDER BY id",
        (rez_id,),
    ).fetchall()
    baglanti.close()

    return render_template("rezervasyon_detay.html", r=rezervasyon, misafirler=misafirler)


def _rezervasyon_durum_guncelle(rez_id, yeni_durum):
    baglanti = baglan()
    mevcut = baglanti.execute(
        "SELECT oda_id, durum FROM rezervasyonlar WHERE id = ?", (rez_id,)
    ).fetchone()

    if mevcut is None:
        baglanti.close()
        return "Rezervasyon bulunamadı.", 404

    if mevcut["durum"] == "İptal Edildi" and yeni_durum in ("Giriş Yapıldı", "Çıkış Yapıldı"):
        baglanti.close()
        return "İptal edilmiş rezervasyona giriş yapılamaz.", 400

    baglanti.execute(
        "UPDATE rezervasyonlar SET durum = ? WHERE id = ?",
        (yeni_durum, rez_id),
    )

    oda_id = mevcut["oda_id"]
    if yeni_durum == "Giriş Yapıldı":
        baglanti.execute(
            "UPDATE odalar SET durum = 'Dolu' WHERE id = ?",
            (oda_id,),
        )
    elif yeni_durum == "Çıkış Yapıldı":
        aktif_konaklama = baglanti.execute(
            "SELECT COUNT(*) FROM rezervasyonlar WHERE oda_id = ? AND durum = 'Giriş Yapıldı'",
            (oda_id,),
        ).fetchone()[0]
        if aktif_konaklama == 0:
            baglanti.execute(
                "UPDATE odalar SET durum = 'Bakımda', bakim_talebi = 1 WHERE id = ? AND durum = 'Dolu'",
                (oda_id,),
            )
    elif yeni_durum == "İptal Edildi":
        aktif_konaklama = baglanti.execute(
            "SELECT COUNT(*) FROM rezervasyonlar WHERE oda_id = ? AND durum = 'Giriş Yapıldı'",
            (oda_id,),
        ).fetchone()[0]
        if aktif_konaklama == 0:
            baglanti.execute(
                "UPDATE odalar SET durum = 'Müsait' WHERE id = ? AND durum = 'Dolu'",
                (oda_id,),
            )

    baglanti.commit()
    baglanti.close()
    return redirect(f"/rezervasyon/{rez_id}")


@bp_rezervasyon.post("/rezervasyon-giris/<int:rez_id>")
def rezervasyon_giris(rez_id):
    return _rezervasyon_durum_guncelle(rez_id, "Giriş Yapıldı")


@bp_rezervasyon.post("/rezervasyon-cikis/<int:rez_id>")
def rezervasyon_cikis(rez_id):
    return _rezervasyon_durum_guncelle(rez_id, "Çıkış Yapıldı")


@bp_rezervasyon.post("/rezervasyon-iptal/<int:rez_id>")
def rezervasyon_iptal(rez_id):
    return _rezervasyon_durum_guncelle(rez_id, "İptal Edildi")
