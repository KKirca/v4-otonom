# Adım 8 — Web harita arayüzü

## Ne yapıldı

- `web/app.py` (Flask) + `web/static/index.html` (Leaflet 1.9.4). `dr/senaryo.py`: tüm katmanları tek grafta birleştirir.
- Başlatma: `bash web/baslat.sh` (ortamı açar, sunucuyu başlatır, tarayıcıyı açar) veya `LC_ALL=C python -m web.app` → http://127.0.0.1:5000
- Kullanım: bölge ve harita tarihi (bugün / 5 Şubat 2023) seçilir, haritada A'ya sonra B'ye tıklanır. Mavi = en kısa rota, yeşil kesikli = en güvenli rota; sağ panelde uzunluk, belirsiz ve gecikmeli yol metreleri. "Örnek A–B" düğmesi `run_emsr`'deki noktaları kullanır. κ kutusu belirsiz yoldan kaçınma şiddetini değiştirir.
- Katmanlar (açılıp kapatılabilir): kapalı (yıkılmış bina, kırmızı), kapalı (fay kırığı, mor), gecikmeli (hasar/sıvılaşma, turuncu), belirsiz ("Possibly damaged", sarı noktalı). Açık rota yoksa en az temizleme gerektiren rota pembe çizilir.
- `tests/test_web.py`: 8 internetsiz API testi (sahte şehir enjekte edilerek).

## API

| Uç nokta | Döndürdüğü |
|---|---|
| `GET /api/bolgeler` | AOI ve tarih listesi |
| `GET /api/senaryo?aoi=AOI17&tarih=bugun` | özet sayılar, harita kutusu, varsayılan A/B, katman GeoJSON'u |
| `GET /api/rota?aoi=AOI17&a=lat,lon&b=lat,lon&kappa=3` | `en_kisa`, `en_guvenli` (GeoJSON + risk), açık rota yoksa `temizleme` |

Hatalı girdi (bozuk koordinat, bölge dışı nokta, bilinmeyen AOI, κ ∉ [0,100]) → HTTP 400 + `{"hata": ...}`.

## Doğrulama (2026-12-15)

- `pytest tests/test_web.py` → 8 passed.
- Gerçek sunucu (port 5057/5058): ana sayfa HTTP 200; `/api/senaryo?aoi=AOI17` → `kapali 26, fay_kapali 0, gecikmeli 686, sivilasma_gecikmeli 433, belirsiz 133, kenar 2219`; `/api/rota` varsayılan A–B → en kısa = en güvenli = 4522 m (676 m belirsiz); `a=0,0` → 400 "Nokta bölgenin dışında".
- Chrome'da sayfa açıldı, "Örnek A–B" tıklandı: panel "Uzunluk 4.522 / 4.522 … İki rota aynı.", haritada 375 çizgi nesnesi (katmanlar + rota) çizildi.

## Neden bu yöntem

- **Flask + Leaflet:** En az bağımlılık (tek pip paketi: Flask). Leaflet tarayıcı tarafında ücretsiz, OSM karolarıyla çalışıyor; tez sunumunda internet varsa doğrudan çalışır.
- **Hesap sunucuda, çizim tarayıcıda:** Rota motoru (A*, katmanlar) Python'da kalıyor; testlerin doğruladığı kodun aynısı. Tarayıcı sadece GeoJSON çiziyor.
- **Senaryo önbelleği:** Bölge grafı ve katmanlar ilk istekte bir kez kurulur (AOI17 ~ birkaç sn, önbellekte yoksa Overpass'tan iner), sonraki rotalar milisaniyeler içinde.
- **Sadece özel kenarlar gönderiliyor:** 2219 kenarın tamamı yerine kapalı/gecikmeli/belirsiz olanlar; harita altlığı zaten OSM.
- **`create_app(senaryo_fn=...)`:** Test, internetsiz sahte şehri enjekte edebiliyor.

## Sınırlamalar

- (2026-12-24) Leaflet 1.9.4 artık `web/static/leaflet/` içinde; internet yoksa OSM altlığı yerine yol ağı çizilir. Yalnız bir bölgenin ilk yüklenişinde yol ağı için internet gerekir.
- EMSR648 AOI'leri (AOI17, AOI16, AOI04) ve iki model bölgesi (Kahramanmaraş ve İslahiye; `docs/ACIKLAMA_ADIM_7_MODEL.md`) seçilebilir. Model bölgelerinde yol kapatma kuralı da seçilir: S7 (varsayılan, K-19) ya da 25 m; API'de `kural=S7` / `kural=25m`.
- Geliştirme sunucusu (Flask), yalnızca yerel kullanım için (127.0.0.1). İnternete açılmamalı.
- Birleşik senaryoda AOI17 A–B rotası 4522 m (sıvılaşma ve fay bu rotayı etkilemiyor, Adım 4–5).
