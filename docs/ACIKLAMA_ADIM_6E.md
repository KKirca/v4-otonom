# Adım 6e: Son ölçüm (K-17)

**Sonuç: GEÇTİ. Üç tohum da kuralı sağladı; K-17'ye göre Adım 6 biter.** Kural, ölçümden önce KARARLAR.md'ye yazıldı ve gönderildi (commit `81c824d`). Ölçüm 2026-12-24'te bir kez yapıldı, çökme olmadı. Sonuç görüldükten sonra kural, eşik, pay ve model değişmedi.

## Nasıl ölçüldü

- Model olasılığı, her Microsoft binasının ve 3 m çevresinin üzerinde ortalanır. Ortalama 0,5'i geçerse bina "enkaz" diye işaretlenir.
- (a) Kahramanmaraş: 1 km × 1 km sahada, iki tarihte aynı binalar sayılır. Enkazsız sayı, enkazlı sayının yarısını geçmemeli; enkazlı sayı en az 10 olmalı.
- (b) Adıyaman 2023-01-18 (depremden önce): tamamı görünen binaların en çok %2'si işaretlenebilir.
- Harita, her görüntüye önceden ölçülmüş kaymayla oturtuldu (`docs/son_olcum_kayma.json`).

## Karar tablosu

| Model | Kahramanmaraş 2022-07-26 (enkazsız) | Kahramanmaraş 2023-02-11 (enkazlı) | Oran (sınır 0,50) | Adıyaman 2023-01-18, yanlış işaretlenen (sınır %2) | Karar |
|---|---|---|---|---|---|
| temiz_seed1 | 8 | 85 | 0,09 | 1 / 1160 (%0,1) | **GEÇTİ** |
| temiz_seed2 | 11 | 122 | 0,09 | 1 / 1160 (%0,1) | **GEÇTİ** |
| temiz_seed3 | 29 | 118 | 0,25 | 3 / 1160 (%0,3) | **GEÇTİ** |

Kahramanmaraş'ta iki görüntüde de tamamı görünen 1358 bina var.

## Yalnız raporlananlar (karara girmez)

| Model | Adıyaman 01-18 → 02-08 (1124 bina) | KATE önce mozaiği → 11 Şubat (1103 bina) | 2022-07-26 → 28 Şubat (1359 bina) |
|---|---|---|---|
| temiz_seed1 | 1 → 75 | 0 → 83 | 8 → 67 |
| temiz_seed2 | 1 → 40 | 0 → 112 | 11 → 86 |
| temiz_seed3 | 3 → 64 | 2 → 110 | 29 → 113 |

Kahramanmaraş BRIGHT etiketleri (piksel ölçüleri Microsoft süzgeciyle):

| Model | Dice | P | R | Sağlam bina, yanlış işaretlenen | Yıkık bina, bulunan |
|---|---|---|---|---|---|
| temiz_seed1 | 0,526 | 0,484 | 0,575 | 118 / 13352 (%0,9) | 115 / 177 (%65,0) |
| temiz_seed2 | 0,518 | 0,471 | 0,576 | 130 / 13352 (%1,0) | 113 / 177 (%63,8) |
| temiz_seed3 | 0,507 | 0,447 | 0,587 | 147 / 13352 (%1,1) | 122 / 177 (%68,9) |

Resim: `outputs/son_olcum_maras.png` (git dışı; `scripts/son_olcum_ciz.py`), işaretlenen binalar iki tarihte yan yana. Tohum 1'e gözle bakıldı: 11 Şubat'taki işaretlerin çoğu yıkımın yoğun göründüğü merkezde. Kuzeydoğudaki küçük ev kümesinin gerçekten yıkık olup olmadığı resimden anlaşılmıyor.

## Sınırlar

1. **İşaretlenen her bina yıkık değil.** BRIGHT'a göre, sağlam ya da yıkık etiketli işaretli binaların yalnız %45–49'u yıkık (örneğin tohum 1: 115 yıkık, 118 sağlam). Yanlış işaret oranı düşük (%1), ama sağlam bina çok olduğu için sayı büyüyor.
2. **Yıkıkların yaklaşık üçte biri kaçırılıyor** (İslahiye provasında yarısından çoğu). Payda yalnız Microsoft haritasında bulunan binalar; haritada olmayan yıkık binalar hesaba girmiyor. "İşaret yok" demek "enkaz yok" demek değildir.
3. **Tohum 3 daha zayıf:** 2022'de 29 yanlış işaret (%2,1). %2 sınırı Kahramanmaraş'ta kural değildi; olsaydı tohum 3 kalırdı.
4. **İki tarih arasındaki fark yalnız enkazdan gelmez.** 2022-07-26 yaz, 23° eğik; 2023-02-11 kış, 30° eğik. Gölge ve pus da işaret sayısını etkileyebilir. Adıyaman 8 Şubat 43° eğik ve bulanık.
5. **Az saha:** iki şehirde birer 1 km karelik saha. Başka şehir, mevsim ve sensör denenmedi.
6. **Kural binaya bakar, yola değil.** İşaretlenen binaların hangi yolu kapattığı ölçülmedi. Eski 84 / 69 sayıları (V3) piksel kümesi sayısıydı; buradaki bina sayılarıyla doğrudan karşılaştırılamaz.
7. **Model yalnız Microsoft haritasıyla kullanılabilir** (süzgeçsiz İslahiye Dice 0,023) ve ticari kullanılamaz (veri lisansları).

Bu ölçüm sırasında varsayılan model `post_best.pth` idi. Sonradan K-18 ile `temiz_seed1` + Microsoft süzgeci varsayılan oldu (`docs/ACIKLAMA_ADIM_7_MODEL.md`).
