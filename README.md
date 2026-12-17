# Otel Rezervasyon Yönetim Sistemi

Python, Flask ve SQLite (`otel.db`) kullanılarak geliştirilmiş, saf HTML5 + CSS3 tabanlı 14 sayfalık Otel Rezervasyon Yönetim Sistemi.

## Kurulum ve Çalıştırma

1. Depoyu klonlayın ve proje klasörüne girin:
   ```bash
   git clone https://github.com/Lawlace/otelyonetim.git
   cd otelyonetim
   ```
2. Sanal ortam (`venv`) oluşturup aktif edin:
   - **Windows (PowerShell):**
     ```powershell
     python -m venv venv
     .\venv\Scripts\activate
     ```
   - **Mac / Linux:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
3. Bağımlılıkları yükleyin:
   ```bash
   pip install -r requirements.txt
   ```
4. Uygulamayı başlatın:
   ```bash
   python app.py
   ```
   Tarayıcıdan `http://127.0.0.1:5000` adresine gidin.

## Testleri Çalıştırma

Pytest testleri `tests/conftest.py` üzerinden geçici/izole test veritabanı kullanır:

```bash
pytest -v
```

Kod kapsama raporu ile çalıştırmak için:

```bash
pytest --cov=.
```

## Sayfa Listesi (14 Sayfa)

| # | Şablon | URL Adresi | Açıklama |
| :--- | :--- | :--- | :--- |
| 1 | `anasayfa.html` | `GET /` | Ana karşılama sayfası |
| 2 | `hakkinda.html` | `GET /hakkinda` | Otel kuralları, oda tipleri ve 7+ gece %10 indirim bilgisi |
| 3 | `kullanicilar.html` | `GET /kullanicilar` | Kayıtlı misafir listesi |
| 4 | `kullanici_ekle.html` | `GET, POST /kullanici-ekle` | Yeni misafir kayıt formu |
| 5 | `giris.html` | `GET, POST /giris` | Kullanıcı giriş sayfası |
| 6 | `sifremi_unuttum.html` | `GET, POST /sifremi-unuttum` | Şifre yenileme sayfası |
| 7 | `musait_odalar.html` | `GET /musait-odalar` | Tarih ve kişi sayısına göre müsait oda arama ve fiyat görme |
| 8 | `rapor.html` | `GET /rapor` | Otel doluluk durumu ve beklenen gelir raporu |
| 9 | `odalar.html` | `GET /odalar` | Oda listesi, durum değiştirme (`Müsait` / `Dolu` / `Bakımda`) ve silme |
| 10 | `oda_ekle.html` | `GET, POST /oda-ekle` | Yeni oda ekleme formu |
| 11 | `oda_guncelle.html` | `GET, POST /oda-guncelle/<id>` | Oda bilgisi ve durum düzenleme formu |
| 12 | `rezervasyonlar.html` | `GET /rezervasyonlar` | Tüm rezervasyonların listesi |
| 13 | `rezervasyon_ekle.html` | `GET, POST /rezervasyon-ekle` | Yeni rezervasyon oluşturma (kapasite, bakım ve çakışma kontrolü) |
| 14 | `rezervasyon_detay.html` | `GET /rezervasyon/<id>` | Tekil rezervasyon detayı, Check-in ve İptal ekranı |

## Ekip Görev Dağılımı

- **Ortak İskelet:** `app.py`, `db.py`, `templates/base.html`, `static/style.css`, `anasayfa.html`, `hakkinda.html`, `tests/conftest.py`
- **Faruk:** Kullanıcı modülü (`feature/kullanici`), Müsait oda arama / fiyat motoru / rapor (`feature/arama-ve-fiyat`), `fix/rezervasyon`, GitHub Actions CI
- **Uğur:** Ortak CSS ve `hakkinda.html`, Oda yönetimi modülü (`feature/oda`), Rezervasyon modülü (`feature/rezervasyon`), `fix/kullanici`, `README.md` ve `Procfile`

## Canlı Yayın (Deploy)

Canlı sunucuda WSGI başlatma komutu [Procfile](Procfile) içinde tanımlıdır (`web: gunicorn app:app`).
