# Otel Rezervasyon Yönetim Sistemi

Python, Flask ve SQLite (`otel.db`) kullanılarak geliştirilmiş, saf HTML5 + CSS3 tabanlı, rol yetkili **15 sayfalık** Otel Rezervasyon Yönetim Sistemi.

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

## Varsayılan Giriş Bilgileri ve Yetki Yapısı

Uygulamada tüm iç sayfalar oturum kontrolü (`@app.before_request`) ile korunur; giriş yapmamış ziyaretçiler otomatik olarak `/giris` sayfasına yönlendirilir. Veritabanı ilk oluşturulduğunda varsayılan yönetici hesabı otomatik tanımlanır:

- **Yönetici (Admin) E-posta:** `admin@otel.com`
- **Yönetici (Admin) Şifre:** `admin123`
- **Rol Ayrımı:**
  - `admin`: Admin paneli (`/admin`), dinamik oda tipi ekleme/silme, kullanıcı yönetimi (`/kullanicilar`, `/kullanici-ekle`), oda ekleme/güncelleme/silme/durum değiştirme ve gelir raporu (`/rapor`) dahil tüm sayfalara erişebilir.
  - `kullanici`: Ana sayfa, oda listesi görüntüleme, müsait oda arama, rezervasyon oluşturma/listeleme/detay ve hakkında sayfalarına erişebilir; yönetim rotalarına erişimi `403` ile engellenir.

## Testleri Çalıştırma

Pytest testleri `tests/conftest.py` üzerinden geçici ve izole test veritabanı kullanır (toplam **30 birim/entegrasyon testi** ve GitHub Actions otomatik CI akışı mevcuttur):

```bash
pytest -v
```

Kod kapsama (coverage) raporu ile çalıştırmak için:

```bash
pytest --cov=.
```

## Sayfa Listesi (15 Sayfa)

| # | Şablon | URL Adresi | Açıklama |
| :--- | :--- | :--- | :--- |
| 1 | `anasayfa.html` | `GET /` | Hızlı erişim menüsü, müsait oda arama çubuğu ve fotoğraflı oda vitrini |
| 2 | `hakkinda.html` | `GET /hakkinda` | Otel kuralları, oda tipleri ve 7+ gece %10 indirim bilgisi |
| 3 | `giris.html` | `GET, POST /giris` | Kullanıcı ve yönetici giriş sayfası (`GET /cikis` ile oturum kapatma) |
| 4 | `sifremi_unuttum.html` | `GET, POST /sifremi-unuttum` | E-posta doğrulamalı şifre yenileme sayfası |
| 5 | `kullanicilar.html` | `GET /kullanicilar` | Kayıtlı kullanıcı ve rol listesi (Admin) |
| 6 | `kullanici_ekle.html` | `GET, POST /kullanici-ekle` | Rol seçimiyle (`kullanici` / `admin`) yeni kullanıcı ekleme formu (Admin) |
| 7 | `admin.html` | `GET /admin` | Özet istatistik kartları, hızlı yönetim ve dinamik oda tipi ekleme/silme paneli (Admin) |
| 8 | `musait_odalar.html` | `GET /musait-odalar` | Tarih ve kişi sayısına göre müsait oda arama ve fiyat hesaplama |
| 9 | `rapor.html` | `GET /rapor` | Otel doluluk oranı, oda tipi dağılımı ve beklenen gelir raporu (Admin) |
| 10 | `odalar.html` | `GET /odalar` | Oda listesi ve admin için durum değiştirme (`Müsait` / `Dolu` / `Bakımda`) / silme |
| 11 | `oda_ekle.html` | `GET, POST /oda-ekle` | Dinamik oda tiplerine bağlı yeni oda ekleme formu (Admin) |
| 12 | `oda_guncelle.html` | `GET, POST /oda-guncelle/<id>` | Oda bilgisi ve durum düzenleme formu (Admin) |
| 13 | `rezervasyonlar.html` | `GET /rezervasyonlar` | Tüm rezervasyonların listesi |
| 14 | `rezervasyon_ekle.html` | `GET, POST /rezervasyon-ekle` | İletişim telefonu ve kişi sayısı kadar 11 hane TC kimlikli misafir kaydıyla rezervasyon oluşturma |
| 15 | `rezervasyon_detay.html` | `GET /rezervasyon/<id>` | Tekil rezervasyon detayı, kayıtlı misafir listesi, Check-in ve İptal ekranı |

## Ekip Görev Dağılımı

- **Ortak İskelet:** `app.py`, `db.py`, `templates/base.html`, `static/style.css`, `anasayfa.html`, `hakkinda.html`, `tests/conftest.py`
- **Faruk:** Kullanıcı modülü (`feature/kullanici`), Müsait oda arama / fiyat motoru / rapor (`feature/arama-ve-fiyat`), Zorunlu giriş / rol yetki ayrımı / Admin paneli ve dinamik oda tipi yönetimi (`feature/yetki-ve-admin`), `fix/rezervasyon`, GitHub Actions CI
- **Uğur:** Ortak lüks tema CSS ve `hakkinda.html`, Oda yönetimi ve dinamik oda tipi entegrasyonu (`feature/oda`), Rezervasyon modülü ve TC kimlik/telefon doğrulamalı dinamik misafir kaydı (`feature/rezervasyon`), Fotoğraflı anasayfa vitrini, `fix/kullanici`, `README.md` ve `Procfile`

## Canlı Yayın (Deploy)

Canlı sunucuda WSGI başlatma komutu [Procfile](Procfile) içinde tanımlıdır (`web: gunicorn app:app`).
