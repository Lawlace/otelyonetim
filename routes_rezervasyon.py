from datetime import datetime
from flask import Blueprint, render_template, request, redirect
from db import baglan

# Ugur - Asama 2 (feature/rezervasyon dalinda gelistirilecek)
# Sayfalar: /rezervasyonlar, /rezervasyon-ekle, /rezervasyon/<id>
bp_rezervasyon = Blueprint("rezervasyon", __name__)


@bp_rezervasyon.get("/rezervasyonlar")
def rezervasyon_listesi():
    baglanti = baglan()
    rezervasyonlar = baglanti.execute(
        """
        SELECT
            r.id,
            r.giris_tarihi,
            r.cikis_tarihi,
            r.kisi_sayisi,
            r.toplam_fiyat,
            r.durum,
            k.ad_soyad AS misafir_ad,
            k.eposta AS misafir_eposta,
            o.oda_no,
            o.tip AS oda_tip
        FROM rezervasyonlar r
        JOIN kullanicilar k ON r.kullanici_id = k.id
        JOIN odalar o ON r.oda_id = o.id
        ORDER BY r.id DESC
        """
    ).fetchall()
    baglanti.close()
    return render_template("rezervasyonlar.html", rezervasyonlar=rezervasyonlar)
