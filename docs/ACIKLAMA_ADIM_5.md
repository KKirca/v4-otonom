# Adım 5 — Sıvılaşma katmanı

## Ne yapıldı

- Veri: USGS Ground Failure ürünü, olay **us6000jllz** (M7,8 Pazarcık), sürüm gf_version 14 (2023-04-14), model **Zhu ve ark. (2017) genel model**. `zhu_2017_general_model.tif` (572 109 bayt; Yusuf'un laptopundaki dosyayla aynı boyut) → `data/sivilasma/`. Raster EPSG:4326, piksel 0,004167° (≈ 460 m × 370 m).
- `dr/katmanlar.py`:
  - `sivilasma_degerleri(G)`: her kenar boyunca 25 m'de bir nokta alır, rasterdan değer okur, **en büyüğünü** kenarın değeri yapar.
  - `sivilasma_geciktir(G, degerler, esik=0.10, carpan=1.0)`: değeri eşiği aşan kenara `carpan × uzunluk` metre eşdeğeri gecikme ekler. **Kapatmaz.** Kenara `liq` değeri yazılır.
- `scripts/run_sivilasma.py`, `tests/test_sivilasma.py` (5 internetsiz test, sentetik GeoTIFF ile).

## Sonuçlar — AOI17 (Türkoğlu), çarpan 1,0

AOI17 sıvılaşma açısından incelenen en riskli bölge: AOI17 pikselleri ortalama 0,114, en büyük 0,371; AOI16 ortalama 0,008, AOI04 0,009 (aynı rasterdan).

| Eşik | Etkilenen kenar | Kenarların %'si | Etkilenen yol (km) | AOI A→B rotası |
|---|---|---|---|---|
| yok | 0 | 0 | 0 | AÇIK, 4270 m |
| 0,05 | 625 | 28,2 | 33,5 | AÇIK, 4270 m |
| **0,10** | **433** | **19,5** | **25,3** | AÇIK, 4270 m |
| 0,20 | 172 | 7,8 | 12,2 | AÇIK, 4270 m |

> **Düzeltme (2026-12-24, K-15):** "Etkilenen yol" artık tek sayımdır. Eski değerler (61,8 / 45,5 / 20,2 km) çift yönlü yolları iki kez sayıyordu. Kenar sayıları, yüzdeler ve rotalar değişmedi.

EMSR hasarı (R=25) ile birlikte: rota her eşikte 4522 m (değişmedi). AOI'nin standart A→B rotası zaten sıvılaşma eşiğini aşan hiçbir kenardan geçmiyor (rotadaki riskli km = 0,00), bu yüzden rota değişmiyor.

Tek bir rotaya bağlı kalmamak için aynı grafta **100 rastgele düğüm çifti** (tohum 0):

| Eşik | Ort. uzama (%) | Rotadaki riskli km (≥0,10) önce → sonra | Rotası değişen çift |
|---|---|---|---|
| 0,05 | 1,35 | 0,246 → 0,210 | 28 |
| **0,10** | **0,85** | **0,246 → 0,188** | **21** |
| 0,20 | 0,21 | 0,246 → 0,220 | 10 |

Çarpan duyarlılığı (100 çift, eşik 0,10): çarpan 0,5 → %0,48 uzama, 16 rota değişti; 1,0 → %0,85, 21; 2,0 → %2,45, 28.

**K-22 ile karşılaştırma:** Eski kayıt, Türkoğlu'da eşik 0,05'te yolların %34,9'unun (1292/3700) işaretlendiğini yazıyor. Bu çalışmada AOI17'de 0,05'te %28,2 (625/2219). Graf farklı (bölge sınırı, OSM tarihi), ama aynı büyüklük mertebesi; 0,05'in çok geniş bir alanı işaretlediği bulgusu tekrar üretildi.

## Neden bu yöntem

**Değer neyi anlatıyor:** USGS bu modelde değeri "pikselde sıvılaşma belirtisi gösteren alanın oranı" olarak veriyor (0–1). 0,10 = pikselin yaklaşık %10'unda sıvılaşma beklenir. Yani bu bir "yol kesin sıvılaştı" olasılığı değil, bölgesel bir yoğunluk.

**Neden kapatma değil gecikme:** Sıvılaşma yolu çoğunlukla oturma, çatlak ve kum kaynamasıyla bozar; tamamen kapatmaz. Ayrıca 460 m'lik bir piksel içinde yolun kendisinin sıvılaşıp sıvılaşmadığını bilemeyiz. Kapatmak, bu belirsiz bilgiye aşırı güvenmek olurdu (HEDEFLER.md Adım 5 de "yolu kapatmadan, gecikme" diyor).

**Neden eşik 0,10 (K-22):** 0,05 bölgedeki yolların %28'ini işaretliyor — neredeyse tüm alçak ova (fiziksel olarak savunulamaz bulunan eski karar tekrar doğrulandı). 0,20 sadece en yoğun çekirdeği alıyor. 0,10 aradaki makul nokta ve eski karara uyumlu.

**Neden gecikme = uzunluk × 1,0:** Maliyet A*'ta metre cinsinden. Bozuk yolda aracın **yarı hızla** gittiğini varsayarsak geçiş süresi 2 kat olur; metre eşdeğeri ek maliyet `L·(v₀/v₁ − 1) = L·(2 − 1) = L`. Uzunlukla orantılı olması önemli: sabit gecikme (örn. hasar için +100 m) kısa ve uzun kenarı aynı cezalandırırdı; sıvılaşma ise yol boyunca yayılan bir etki. Çarpan bir varsayım; duyarlılığı 0,5 ve 2,0 ile raporlandı.

**Neden kenar boyunca en büyük değer:** Kenarın herhangi bir parçası riskli piksele giriyorsa araç o parçadan geçecek. Ortalama, uzun bir kenarın küçük riskli parçasını sulandırırdı. 25 m adım, 460 m pikselden çok küçük, yani hiçbir piksel atlanmaz.

### Matematik

Kenar maliyeti (değişmeyen `edge_cost`): `c(e) = L(e) + gecikme(e)`.
Sıvılaşmayla: `gecikme(e) += k·L(e)·𝟙[p(e) > τ]`, `p(e) = max_{t∈[0,1]} raster(e(t))`.
A* sezgiseli düz çizgi mesafesi; gecikme negatif olmadığından sezgisel hâlâ kabul edilebilir (admissible), A* en iyi rotayı bulur.

## Alternatifler

| Seçenek | Neden seçilmedi |
|---|---|
| Olasılıkla orantılı ceza `k·p·L` | Eşik kararı (K-22) ve HEDEFLER "eşik" diyor; yine de ileride denenebilir |
| Kenar orta noktası | Uzun kenarlarda riskli parçayı kaçırır |
| Zhu 2015 / jessee_2018 | Zhu 2017 USGS'in tercih ettiği ("preferred": true) sıvılaşma modeli |

## Sınırlamalar

- Piksel ≈ 460 m: tek bir sokağı değil, mahalleyi niteliyor.
- Model, depremin yer sarsıntısına (ShakeMap v17) dayanan bölgesel bir tahmin; sahada gözlenmiş sıvılaşma değil.
- Yarı hız (çarpan 1,0) bir varsayım; saha verisiyle kalibre edilmedi.
