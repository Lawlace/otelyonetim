from datetime import datetime
from flask import Blueprint

# Sayfalar: /musait-odalar, /rapor ve fiyat/indirim hesaplama fonksiyonlari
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
