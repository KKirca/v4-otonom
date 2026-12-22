# Adım 7 — "Emin değilim" bilgisi: en kısa ve en güvenli rota

## Ne yapıldı

- `dr/belirsiz.py` (yeni):
  - `belirsiz_poligonlar(prob, T, ..., alt=0.2, ust=0.5)`: model olasılığı [0,2; 0,5) bandındaki bölgeler.
  - `belirsiz_isaretle(G, poligonlar, R=25)`: yakın kenarlara `uncertain=True` yazar. **Maliyeti değiştirmez.**
  - `guvenli_graf(G, kappa)`: grafın **kopyasında** belirsiz kenarlara `κ × uzunluk` ek gecikme.
  - `iki_rota(G, A, B, kappa=3)`: en kısa = değişmeyen `shortest_route(G)`; en güvenli = `shortest_route(guvenli_graf(G))`. İkisi de aynı `edge_cost`, aynı A*, aynı sezgiseli kullanır (CLAUDE.md kuralı).
  - `rota_riski(G, path)`: gerçek uzunluk, belirsiz kenar sayısı/metresi, gecikmeli ve kapalı kenarlar.
  - `kalibrasyon(prob, y)`: olasılık kutusu başına gerçek hasar oranı.
- `scripts/run_belirsiz.py`, `tests/test_belirsiz.py` (8 internetsiz test).

## Belirsizliğin kaynağı

1. **Uzman haritasında (EMSR):** Copernicus analistlerinin kendisi "Possibly damaged" (muhtemelen hasarlı) sınıfıyla "emin değilim" diyor. AOI17'de 18 blok → R=25 m'de 133 belirsiz kenar (2219 kenardan).
2. **Modelde:** olasılık 0,5'in (tespit eşiği) altında ama sıfıra yakın değilse. Bandın anlamlı olduğunun kanıtı — eski 3 kanal modelin KATE-CD test setindeki kalibrasyonu (`--kalibrasyon`, 9 961 472 piksel):

| Olasılık | Piksel % | Gerçekten hasarlı oranı |
|---|---|---|
| [0,00; 0,05) | 93,37 | 0,009 |
| [0,05; 0,20) | 3,30 | 0,132 |
| **[0,20; 0,50)** | **1,53** | **0,276** |
| [0,50; 0,80) | 1,06 | 0,556 |
| [0,80; 1,00] | 0,74 | 0,734 |

[0,2; 0,5) bandındaki piksellerin %27,6'sı gerçekten hasarlı: tespit eşiğinin altında kaldığı için yok sayılıyor ama "güvenli" de değil — "emin değilim" sınıfının tanımı tam olarak bu. Bant sınırı 0,2: altındaki kutuda oran %13'e, 0,05 altında %0,9'a düşüyor.

## Sonuçlar — AOI17 (R=25)

Standart A→B (`run_emsr` ile aynı noktalar, aynı hasar kuralları):

| κ | Rota | Uzunluk (m) | Belirsiz kenar | Belirsiz (m) |
|---|---|---|---|---|
| 1 / 3 / 10 | en kısa | 4522 | 1 | 676 |
| 1 / 3 / 10 | en güvenli | 4522 | 1 | 676 |

İki rota aynı. Neden: tek belirsiz kenar, B noktasına giden son 676 m'lik ana yol (rotanın 54 kenarından 52.'si); B'ye başka yoldan ulaşılamıyor. κ=10'da (6760 m eşdeğer ceza) bile seçiliyor, yani **kaçınılmaz**. Bu bir hata değil; sistem "bu rotada kaçınılmaz bir belirsiz parça var" bilgisini raporluyor.

Tek bir A–B çiftine bağlı kalmamak için aynı grafta 100 rastgele düğüm çifti (tohum 0, κ=3):

| Ölçü | En kısa | En güvenli |
|---|---|---|
| Rotası farklı çift | – | 26 / 100 |
| Ortalama ek uzunluk | – | +64,1 m |
| Ortalama belirsiz yol (m/rota) | 88,3 | 33,0 (−%63) |
| Belirsiz yol içeren rota | 35 | 15 |

En belirgin örnek (düğüm 8281273430 → 2387826191): en kısa 2650 m (919 m belirsiz), en güvenli 3644 m (0 m belirsiz).

## Neden bu yöntem

**Neden ayrı bir katman (maliyete gömmek yerine):** Belirsiz bilgi "kapalı" ya da "gecikmeli" kadar net değil. Onu kalıcı olarak maliyete koymak bir karar dayatır. Ayrı işaret, aynı grafta iki farklı tercihi (zamana karşı riske) yan yana sunmayı sağlar; kararı sahadaki ekip verir.

**Neden iki rota:** Afet lojistiğinde klasik ödünleşim: en hızlı rota belirsiz yoldan geçebilir; o yol gerçekten kapalıysa araç geri döner ve çok zaman kaybeder. En güvenli rota biraz uzun ama sürpriz riski az.

**Ceza neden `κ × uzunluk`:** Risk, belirsiz yolda geçirilen mesafeyle artar (maruz kalma). κ=3'ün anlamı: "1 m belirsiz yoldan kaçınmak için 3 m'ye kadar fazladan yol kabul ederim". Sabit ceza, kısa ve uzun belirsiz kenarı aynı sayardı.

### Matematik

En kısa: `min_P Σ_{e∈P} c(e)`, `c(e) = L(e) + gecikme(e)` (kapalı kenar yok).
En güvenli: `min_P Σ_{e∈P} [c(e) + κ·L(e)·𝟙(e belirsiz)]`.
Ek terim negatif olmadığından düz çizgi sezgiseli hâlâ alt sınır (admissible) → A* yine en iyi yolu bulur. κ → ∞ belirsiz kenarı "son çare" yapar ama kapatmaz: tek yol oysa yine kullanılır (AOI17'deki durum, test: `test_tum_alternatifler_belirsizse_en_guvenli_yine_de_rota_verir`).

## Alternatifler

| Seçenek | Neden seçilmedi |
|---|---|
| Belirsiz kenarı kapatmak | Tek erişim yolu belirsizse hedef ulaşılamaz olur (AOI17'de B) |
| Beklenen maliyet `p·C_kapalı + (1−p)·L` | Kenar başına kalibre edilmiş p gerekir; EMSR'de p yok |
| k en kısa yol (Yen) | Alternatifleri verir ama hangisinin "güvenli" olduğunu söylemez |
| Pareto (çok amaçlı) rota | Daha doğru ama sunumu karmaşık; κ taraması aynı bilgiyi basitçe veriyor |

## Sınırlamalar

- κ=3 bir tercih; kalibre edilmedi. κ=1/3/10 tablosu üretiliyor.
- Kalibrasyon KATE-CD test setinde; Maxar sahasında olasılıkların aynı anlama geldiği **doğrulanmadı** (Adım 6'daki alan kayması bulgusu bunu şüpheli kılıyor).
- AOI17'de A–B rotası için iki rota aynı (kaçınılmaz belirsiz kenar); farkı 100 çift istatistiği ve örnek çift gösteriyor.
