# Adım 2 — Deprem günündeki yol haritası

## Ne yapıldı

- `dr/routing.py` → `load_graph(bati, guney, dogu, kuzey, tarih=None)`. `tarih="2023-02-05"` verilirse yol ağı, OpenStreetMap veritabanının **5 Şubat 2023 00:00 UTC** anındaki hâlinden kurulur (deprem 6 Şubat 01:17 UTC).
- `dr/overpass.py` (yeni): Overpass isteklerini güvenli yapan katman.
- `scripts/graf_karsilastir.py` (yeni): Aynı AOI için bugünkü ve tarihli grafı karşılaştırır.
- `scripts/run_emsr.py`: isteğe bağlı `--tarih` (verilmezse eski davranış).
- `tests/test_tarihli_osm.py`: 7 internetsiz test.

## Sonuçlar (AOI17, Türkoğlu)

`LC_ALL=C python -m scripts.graf_karsilastir AOI17` çıktısı:

| Harita | Düğüm | Kenar | Toplam yol (km) | Hasarsız rota (m) |
|---|---|---|---|---|
| Bugün (önbellekteki OSM, 2026-10-02 tarihli) | 762 | 2219 | 105,57 | 4270 |
| 2023-02-05 | 397 | 1130 | 66,44 | 4081 |
| Fark | 365 | 1089 | 39,14 | 189 |

> **Düzeltme (2026-12-24, K-15):** km toplamları artık tek sayımdır; çift yönlü yol bir kez sayılır. Eski değerler (200,06 / 122,63 / fark 77,42 km) çift yönlü yolları iki kez sayıyordu. Düğüm, kenar ve rota sayıları değişmedi.

Tarihin gerçekten uygulandığının bağımsız kontrolü (AOI17 kutusunda `way["highway"]` sayısı, maps.mail.ru Overpass):

| OSM tarihi | Yol (way) sayısı |
|---|---|
| 2023-02-05 | 228 |
| 2023-03-01 | 384 |
| 2024-01-01 | 445 |
| bugün | 583 |

Hasar senaryosunun deprem günü haritasında çalıştırılması (`run_emsr AOI17 --tarih 2023-02-05`):

| R (m) | Kapalı | Gecikmeli | Durum | Gerçek uzunluk (m) |
|---|---|---|---|---|
| 10 | 5 | 19 | AÇIK | 4081 |
| 25 | 10 | 231 | TEMİZLEME GEREKLİ (2 segment) | 4391 |
| 40 | 11 | 274 | TEMİZLEME GEREKLİ (2 segment) | 4391 |

Bugünkü haritada R=25 için rota **açık** (4522 m). Deprem günü haritasında ise aynı hasar, alternatif yol az olduğu için rotayı kesiyor ve 2 segmentin temizlenmesi gerekiyor.

## Neden bu yöntem

**Sorun:** Bugünkü OSM, depremden sonra gönüllülerin (HOT – Humanitarian OpenStreetMap Team) eklediği yolları içerir. Deprem günü bir yardım aracının elindeki harita bu değildi. Bugünkü haritayla yapılan rota, "o gün bilinen" ağdan daha iyimser olabilir.

**Çözüm:** Overpass API'nin "attic" (geçmiş) sorgusu. Sorgunun başına `[date:"2023-02-05T00:00:00Z"]` eklenince sunucu, her nesnenin o tarihteki sürümünü döndürür. OSMnx bu ayarı `ox.settings.overpass_settings` üzerinden kabul eder (OSMnx 2.1.1 belgesi aynı örneği verir).

**Neden ayrı bir istek katmanı (`dr/overpass.py`):**
1. overpass-api.de bu bilgisayarın IP'sini kalıcı engelledi. Engel cevabı HTTP **200** ile geliyor (`{"error": "... permanently banned ..."}`); OSMnx bunu hata saymıyor ve önbelleğe yazabiliyor. Katman, içinde `elements` olmayan cevabı reddeder.
2. OSMnx 429/504 hatasında 55 sn bekleyip **sınırsız** tekrar dener. Otonom çalışmada bu sonsuz bekleme demek. Katman sunucu başına en fazla 3 deneme yapar, bekleme `5·2^i` sn (5, 10, 20) — üstel geri çekilme.
3. Her Overpass sunucusu geçmiş veriyi tutmaz ("museum file" hatası; örn. overpass.osm.ch). Bu cevap gelince beklemeden sonraki sunucuya geçilir.
4. Önbellek anahtarı sunucu adresinden bağımsızdır (sorgu metninin SHA-1'i): aynı sorgu bir kez indirilir.
5. Önce OSMnx'in eski önbelleğine bakılır. Böylece Adım 1'de indirilen bugünkü AOI17 haritası değişmez ve 4270 m / 4522 m sonucu korunur.

Uygulama, OSMnx'in iç fonksiyonu `osmnx._overpass._overpass_request`'i yalnızca `with overpass_yonlendir(...)` bloğu içinde değiştirir; blok bitince eski hâline döner (test bunu kontrol ediyor).

### Matematik: üstel geri çekilme

Deneme `i = 0, 1, 2` sonrasında bekleme `t_i = T·2^i`, T = 5 sn. Son denemeden sonra beklenmez, yani n = 3 denemede sunucu başına en kötü toplam bekleme `T·(2^(n−1) − 1) = 5·(4 − 1) = 15 sn` (5 + 10). Sabit aralıklı tekrarın aksine, sunucu doluysa yükü katlanarak azaltır; kalıcı hatalarda (403, "museum") hiç beklenmez.

### Neden hasarsız rota kısaldı?

2023 grafında daha az yol var ama rota 4081 m, bugünkü 4270 m. Nedeni: A ve B noktaları **en yakın kavşağa** bağlanıyor. Az kavşaklı 2023 grafında en yakın kavşaklar farklı yerlere düşüyor, yani rota aynı iki kavşak arasında ölçülmüyor. Bu fark "2023'te daha kısa yol vardı" anlamına gelmez. Doğru karşılaştırma ölçüsü düğüm/kenar/km sayılarıdır.

## Alternatifler

| Seçenek | Neden seçilmedi |
|---|---|
| Geofabrik geçmiş çıkarımları (`.osh.pbf`) | OSM hesabıyla giriş istiyor; tek AOI için yüzlerce MB |
| ohsome API (HeiGIT) | Geometri döndürür, düğüm kimliği vermez; OSMnx grafına çevirmek için kavşakları yeniden üretmek gerekir |
| Kendi Overpass sunucusu | Gezegen geçmiş dosyası (~100+ GB) gerekir |
| OSMnx'in varsayılan tekrar mekanizması | Sınırsız bekleme, tek sunucu |

## Sınırlamalar

- **OSM'nin o günkü hâli, yolların o günkü gerçek hâli değildir.** 2023-02-05 OSM'si eksikti (228 yol); depremden sonraki haftalarda gönüllüler ekledi (bir ayda 384).
- Tarihli sorgu yalnızca maps.mail.ru sunucusundan alınabildi. Sunucu ara ara 504 veriyor; tek sunucuya bağımlılık riski var. Sonuç `cache/tarihli/` içinde saklanıyor (git'e girmez).
- `osmnx._overpass._overpass_request` OSMnx'in "özel" (alt çizgili) fonksiyonu. OSMnx sürümü değişirse kırılabilir; test bunu yakalar.
- "Bugün" grafı aslında önbellekteki 2026-10-02 tarihli OSM'dir (`timestamp_osm_base`).

## Nasıl çalıştırılır

```bash
LC_ALL=C python -m scripts.graf_karsilastir AOI17                 # tablo + outputs/graf_karsilastir_AOI17.csv
LC_ALL=C python -m scripts.run_emsr AOI17 --tarih 2023-02-05      # hasar senaryosu deprem günü haritasında
```
