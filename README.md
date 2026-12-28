# Otel Rezervasyon Yönetim Sistemi

![CI](https://github.com/Lawlace/otelyonetim/actions/workflows/ci.yml/badge.svg)

**Canlı Yayın (Demo) Adresi:** https://otelyonetimaku-h8gzhqh0hqaza3cr.spaincentral-01.azurewebsites.net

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

Uygulamada tüm iç sayfalar oturum kontrolü (`@app.before_request`) ile korunur; giriş yapmamış ziyaretçiler otomatik olarak `/giris` sayfasına yönlendirilir. Veritabanı ilk oluşturulduğunda varsayılan hesaplar otomatik tanımlanır:

- **Yönetici (Admin):** `admin@otel.com` / `admin123`
- **Resepsiyon Görevlisi:** `resepsiyon@otel.com` / `resepsiyon123`
- **Kat Görevlisi (Temizlik / Bakım):** `katgorevlisi@otel.com` / `gorevli123`
- **Rol Ayrımı:**
  - `admin`: Admin paneli (`/admin`), kat görevlisi paneli (`/kat-gorevlisi`), dinamik oda tipi ekleme/silme, kullanıcı yönetimi (`/kullanicilar`, `/kullanici-ekle`), oda ekleme/güncelleme/silme/durum değiştirme ve gelir raporu (`/rapor`) dahil tüm sayfalara erişebilir.
  - `kat_gorevlisi`: Üst menüde ve uygulamada **yalnızca** Kat Görevlisi Paneline (`/kat-gorevlisi`) erişebilir; diğer tüm menü ve sayfalara erişimi `403` ile yasaktır. Panelde yalnızca bakıma ihtiyacı olan odalar (boşalan veya resepsiyonun bakım talebi açtığı odalar) listelenir ve tek işlem seçeneği **Bakım Tamamlandı** butonudur.
  - `resepsiyon`: Ana sayfa, oda listesi, müsait oda arama, rezervasyon oluşturma/listeleme/detay ve hakkında sayfalarına erişebilir; dolu odalar için **Bakım Talebi Oluştur** butonuyla kat görevlilerine bildirim gönderebilir ve dolu odadan çıkış yaptığında (**Çıkış Yap / Müsait Yap**) otomatik bakım talebi oluşturarak odayı kat görevlisi bakımına (`Bakımda`) aktarır. Kat görevlisi bakımı tamamladıktan sonra oda tekrar `Müsait` olur.
  - `kullanici`: Ana sayfa, oda listesi görüntüleme, müsait oda arama, rezervasyon oluşturma/listeleme/detay ve hakkında sayfalarına erişebilir; yönetim, resepsiyon oda durumu ve kat görevlisi rotalarına erişimi `403` ile engellenir.

## Statik Analiz ve Testleri Çalıştırma

Kod stili ve karmaşıklık denetimi (`ruff.toml`) için:

```bash
python -m ruff check .
python -m ruff format --check .
```

Pytest birim, entegrasyon ve dal kapsamı (`--cov-branch`) testleri için:

```bash
python -m pytest -v --cov=. --cov-branch --cov-report=term-missing
```

## Sayfa Listesi (15 Sayfa)

| # | Şablon | URL Adresi | Açıklama |
| :--- | :--- | :--- | :--- |
| 1 | `anasayfa.html` | `GET /` | Hızlı erişim menüsü, müsait oda arama çubuğu ve fotoğraflı oda vitrini |
| 2 | `hakkinda.html` | `GET /hakkinda` | Otel kuralları, oda tipleri ve 7+ gece %10 indirim bilgisi |
| 3 | `giris.html` | `GET, POST /giris` | Kullanıcı, kat görevlisi ve yönetici giriş sayfası (`GET /cikis` ile oturum kapatma) |
| 4 | `kullanicilar.html` | `GET /kullanicilar` | Kayıtlı kullanıcı ve rol listesi (Admin) |
| 5 | `kullanici_ekle.html` | `GET, POST /kullanici-ekle` | Rol seçimiyle (`kullanici` / `kat_gorevlisi` / `admin`) yeni kullanıcı ekleme formu (Admin) |
| 6 | `admin.html` | `GET /admin` | Özet istatistik kartları, hızlı yönetim ve dinamik oda tipi ekleme/silme paneli (Admin) |
| 7 | `kat_gorevlisi.html` | `GET /kat-gorevlisi` | Boşalan / bakım gerektiren odalar listesi ve temizlik sonrası müsait duruma alma paneli (Kat Görevlisi & Admin) |
| 8 | `musait_odalar.html` | `GET /musait-odalar` | Tarih ve kişi sayısına göre müsait oda arama ve fiyat hesaplama |
| 9 | `rapor.html` | `GET /rapor` | Otel doluluk oranı, oda tipi dağılımı ve beklenen gelir raporu (Admin) |
| 10 | `odalar.html` | `GET /odalar` | Oda listesi; admin için tam yönetim, kat görevlisi için yalnızca bakım/temizlik geçişi |
| 11 | `oda_ekle.html` | `GET, POST /oda-ekle` | Dinamik oda tiplerine bağlı yeni oda ekleme formu (Admin) |
| 12 | `oda_guncelle.html` | `GET, POST /oda-guncelle/<id>` | Oda bilgisi ve durum düzenleme formu (Admin) |
| 13 | `rezervasyonlar.html` | `GET /rezervasyonlar` | Tüm rezervasyonların listesi |
| 14 | `rezervasyon_ekle.html` | `GET, POST /rezervasyon-ekle` | İletişim telefonu ve kişi sayısı kadar 11 hane TC kimlikli misafir kaydıyla rezervasyon oluşturma |
| 15 | `rezervasyon_detay.html` | `GET /rezervasyon/<id>` | Tekil rezervasyon detayı, kayıtlı misafir listesi, Check-in, Check-out ve İptal ekranı |

## Ekip Görev Dağılımı

- **Ortak İskelet:** `app.py`, `db.py`, `templates/base.html`, `static/style.css`, `anasayfa.html`, `hakkinda.html`, `tests/conftest.py`
- **Faruk:** Kullanıcı modülü (`feature/kullanici`), Müsait oda arama / fiyat motoru / rapor (`feature/arama-ve-fiyat`), Zorunlu giriş / rol yetki ayrımı / Admin paneli ve dinamik oda tipi yönetimi (`feature/yetki-ve-admin`), Dolu oda ve kullanılan oda tipi silme korumaları (`feature/silme-kurallari`), Kat görevlisi rolü ve temizlik/bakım paneli (`feature/kat-gorevlisi`), `fix/rezervasyon`, GitHub Actions CI
- **Uğur:** Ortak lüks tema CSS ve `hakkinda.html`, Oda yönetimi ve dinamik oda tipi entegrasyonu (`feature/oda`), Rezervasyon modülü ve TC kimlik/telefon doğrulamalı dinamik misafir kaydı (`feature/rezervasyon`), Şifre sıfırlama kaldırımı ve gelecek tarihli müsaitlik motoru, Fotoğraflı anasayfa vitrini, `fix/kullanici`, `README.md` ve `Procfile`

## Canlı Yayın (Deploy)

Canlı sunucuda WSGI başlatma komutu [Procfile](Procfile) içinde tanımlıdır (`web: gunicorn app:app`).
