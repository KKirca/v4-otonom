# Adım 4 — Fay hattı katmanı

## Ne yapıldı

- Veri: USGS, Reitman ve ark. (2023), *Fault Rupture Mapping of the 6 February 2023 Kahramanmaraş, Türkiye, Earthquake Sequence from Satellite Data*, v1.1 (Şubat 2024), DOI 10.5066/P985I7U2. Katman: `surface_rupture_lines` (WorldView görüntülerinden 1:1.500 ölçekte çizilmiş yüzey kırığı çizgileri, 2263 çizgi). ScienceBase'den indirildi → `data/fay/` (git'e girmez).
- `dr/katmanlar.py`:
  - `fay_cizgileri(G)`: GeoJSON'u okur, grafın UTM koordinatına çevirir, graf kutusu + 1 km dışındakileri atar.
  - `fay_kapat(G, cizgiler, R=20)`: `close_edges_near` ile kırığa R metreden yakın kenarları kapatır, `fault=True` ile işaretler, **yeni** kapanan kenar sayısını döner (hasardan zaten kapalı olanı saymaz).
  - `fay_mesafesi(G, cizgiler)`: yol ağının kırığa en yakın uzaklığı.
- `dr/aoi.py`: AOI kutusu, A/B noktaları, EMSR kuralları ve gerçek uzunluk — `run_emsr` ile aynı tanımlar, diğer betikler ve web arayüzü için ortak.
- `scripts/run_fay.py`: rapor betiği. `tests/test_fay.py`: 5 internetsiz test.

## Sonuçlar (`LC_ALL=C python -m scripts.run_fay AOI17 AOI16`)

**AOI17 (Türkoğlu):** Graf kutusunun 1 km yakınında 9 kırık çizgisi var ama yol ağına en yakın kırık **890 m** uzakta. R = 1, 20, 50 m için kapanan kenar **0**; rota değişmiyor (hasarsız 4270 m, EMSR R=25 ile 4522 m). Yani AOI17'de fay katmanının etkisi yok — bu bir hata değil, coğrafi gerçek.

**AOI16 (fayın geçtiği bölge):** 24 kırık çizgisi, yol ağına mesafe 0 m.

| Senaryo | R (m) | Fay kapattı | Toplam kapalı | Durum | Rota (m) |
|---|---|---|---|---|---|
| hasarsız (AOI A→B) | – | 0 | 0 | AÇIK | 6290 |
| sadece fay | 1 | 30 | 30 | AÇIK | 6290 |
| sadece fay | 20 | 48 | 48 | AÇIK | 6290 |
| sadece fay | 50 | 110 | 110 | AÇIK | 6290 |
| EMSR R=25 | – | 0 | 56 | AÇIK | 6400 |
| EMSR R=25 + fay | 20 | 48 | 104 | AÇIK | 6400 |
| fayın iki yakası, hasarsız | – | 0 | 0 | AÇIK | 1276 |
| fayın iki yakası | 1 / 20 / 50 | 30 / 48 / 110 | aynı | AÇIK | 3840 |

AOI'nin standart A→B rotası fayı geçmediği için değişmiyor. Fayı geçmek zorunda olan bir yolculukta (en uzun kırık çizgisinin ortasından, çizgiye dik yönde 400 m iki yana konan A'/B' noktaları) rota **1276 m → 3840 m** (+2564 m, ×3,0) uzuyor. R=1'de bile aynı sonuç: kırığı fiilen kesen yol kapanınca araç kırığın açıklık bıraktığı bir yerden dolaşıyor.

## Neden bu yöntem

**Neden kapatma (gecikme değil):** Yüzey kırığı, yolu metrelerce yanal ötelenmeyle fiziksel olarak keser (Pazarcık fayında birkaç metreye varan ötelenme ölçüldü). Bu, yavaşlayarak geçilecek bir engel değil; kamyon için kapalı yol. Bu yüzden hasarın "Destroyed" sınıfı gibi kapatma kuralı kullanıldı.

**Geometri:** Kenar `e` ile kırık çizgisi `f` için
`kapat(e) ⇔ mesafe(e, f) ≤ R ⇔ e ∩ buffer(f, R) ≠ ∅`.
Aynı kural `close_edges_near` içinde var ve çizgi için çalıştığı T10 testiyle zaten doğrulanmıştı; yeni kod yazmak yerine aynı fonksiyon kullanıldı.

**R neden 20 m (varsayılan):**
- Çizgiler 1:1.500 ölçekte çizildi; bu ölçekte çizim hatası birkaç metre.
- Kenar geometrisi yolun **orta çizgisi**; gerçek yol 7–10 m genişlikte, yarısı ~5 m.
- Kırık tek bir çizgi değil, birkaç on metrelik bir deformasyon kuşağı (dağılmış çatlaklar).
Bu üçü toplanınca 20 m makul bir orta değer. Duyarlılık için 1 m ("salt kesişme") ve 50 m de raporlandı.
**Not:** R=0 kullanılamaz: `LineString.buffer(0)` boş geometri döndürür, hiçbir kenar kapanmaz. "Salt kesişme" için R=1 m kullanıldı.

## Alternatifler

| Seçenek | Neden seçilmedi |
|---|---|
| `simple_fault` katmanı (InSAR'dan, kaba) | Konum hassasiyeti düşük; yol düzeyinde kapatma için kaba |
| Sadece kesişme (R≈0) | Çizim hatası ve deformasyon kuşağını yok sayar; yine de duyarlılık tablosunda var |
| Fayı gecikme olarak eklemek | Ötelenmiş yol fiziksel olarak geçilmez |

## Sınırlamalar

- Kırık çizgileri yer yer kesik (haritalanamayan boşluklar var: veri setinde ayrıca `observation_gaps` katmanı mevcut). Bu boşluklardan geçen yollar kapanmıyor; AOI16'da R=50'de bile rotanın hâlâ açık kalması bundan olabilir — **doğrulanmadı**.
- Köprü/viyadük ayrımı yapılmıyor.
- AOI17'de etki sıfır; fay katmanının etkisi sadece AOI16'da gösterildi. AOI16'nın bugünkü yol ağı bu çalışmada mail.ru Overpass sunucusundan indirildi (AOI17 ile aynı önbellek tarihi değil).
