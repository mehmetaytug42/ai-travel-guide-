# YZ Destekli Gezi Rehberi

Strapi, Python otomasyon motoru ve Streamlit arayuzunden olusan uc uca gezi rehberi projesi.

## Tek komutla calistirma

Windows'ta proje kokunden:

```powershell
.\start.bat
```

Bu komut Strapi backend'i baslatir, bootstrap ile `TR` ve `EN` locale kayitlarini hazirlar, Python icin full-access `STRAPI_API_TOKEN` degerini `backend/.env` dosyasina yazar, scraper/ceviri/gorsel/media seed akisini calistirir ve Streamlit arayuzunu `http://127.0.0.1:8501` adresinde acar.

Pollinations'in guncel API'si anahtar istediginde `POLLINATIONS_API_KEY` degerini proje kokundeki `.env` dosyasina ekleyin. Anahtar yoksa otomasyon Pollinations endpoint'lerini dener, hatayi loglar ve demo akisini bozmamak icin yerel bir JPG placeholder gorseli yine Strapi `/api/upload` uzerinden Media Library'ye yukler.

Kapak gorsellerini tekrar uretmek/yuklemek icin:

```powershell
.\.venv\Scripts\python -m automation.regenerate_covers --only-missing-or-svg
```

Yerle alakali, uzerinde yazi olmayan Wikimedia fotograf kapaklarini yuklemek icin:

```powershell
.\.venv\Scripts\python -m automation.upload_wikimedia_covers
```

Projeyi durdurmak icin:

```powershell
.\stop.bat
```

## Mimari

- `backend/`: Strapi v5 backend. `City` ve `Place` collection type'lari, one-to-many iliski ve i18n ayarlari burada.
- `automation/`: BeautifulSoup + requests scraper, deep-translator ceviri, Pollinations gorsel uretimi ve Strapi `/api/upload` media yukleme akisi.
- `frontend/`: Streamlit arayuzu. Sehir secimi yapar, mekanlari Strapi REST API'den JWT ile ceker ve kartlar halinde gosterir.
- `scripts/`: Baslatma/durdurma otomasyonlari.

## Manuel komutlar

Backend:

```powershell
cd backend
npm run start
```

Seed:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m automation.main
```

Frontend:

```powershell
.\.venv\Scripts\streamlit run frontend\app.py
```

## Guvenlik notu

`backend/.env` icindeki `STRAPI_API_TOKEN` full-access token'dir. Lokal gelistirme icin uretildi; repoya veya herkese acik ortamlara paylasilmamalidir.
