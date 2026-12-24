# Adım 6c (ara rapor): BRIGHT ile yeniden eğitim, 3 tohum

> **Sonradan eklenen not (2026-12-24):** EBD'nin 162 karosu İslahiye'de; 142'si BRIGHT'ın İslahiye karolarına biniyor (`docs/SIZINTI_ISLAHIYE.md`). `bright_post` modelleri EBD ile de eğitildiği için tohum 1, 2, 3 ve uzun tohum 2'nin İslahiye Dice'ı (0,157 / 0,057 / 0,119 / 0,136) **bağımsız ölçüm değildir**. `post_best` (0,068) EBD görmedi; onun İslahiye değeri bu sızıntıdan etkilenmez.

**Durum: madde 20 ve 21 bitti, madde 22 yapılmadı.** Etiket resmi (`outputs/bright_kontrol.png`) onaylanana kadar Kahramanmaraş, KATE test, `negatif_kontrol.py` ve `inputs/` Maxar görüntüleri kullanılmadı. Bu yüzden **Adım 6 ölçütü (enkazsız görüntüde açıkça daha az tespit) henüz ölçülmedi.** Sonuçlar adaydır: Eğitim, resim onaylanmadan önce Yusuf ve Kuzey'in kararıyla başladı (DURUM.md, 2026-12-23).

Varsayılan model bu adımda değişmedi (`checkpoints/post_best.pth`). Sonradan K-18 ile `temiz_seed1` + Microsoft süzgeci oldu.

## Ayarlar (K-10)

- `scripts/train_bright.py`: 3 kanallı U-Net, epoch başına 2000 örnek, batch 8, AMP, sabır 10 epoch, en fazla 40 epoch.
- Kayıp: BCE (geçerli piksellerde) + grup Dice. Etiket 2 (hasarlı) ve Maxar'ın kapsamadığı pikseller kayba girmiyor.
- Havuzlar: BRIGHT-Maxar sonra 0,45 (Antakya 130, Osmaniye 179, Gaziantep 180 karo), KATE sonra 0,25, EBD sonra 0,10, önce görüntüleri 0,20 (BRIGHT/KATE/EBD eşit). Her grupta artırmadan sonra en az 3 enkazlı karo; gerçekleşen ortalama 4,5–4,8.
- Gaziantep karoları ×1,1469 büyütülüyor (0,35 m → 0,3052 m). Diğer şehirler zaten test piksel boyunda.
- Seçim: her epoch sonunda (İslahiye Dice + KATE val Dice) / 2, en yükseği kaydedilir. Çöküş alarmı: doğrulamada en büyük olasılık 3 epoch üst üste < 0,05.

## Madde 20: yol seçimi (tohum 1, 10 epoch)

| Yol | En yüksek İslahiye Dice | Çöküş |
|---|---|---|
| Sıfırdan, lr 1e-4 | 0,0521 | yok |
| `post_best.pth`'den devam, lr 1e-5 | **0,0567** | yok |

Seçilen yol: devam. Fark küçük (0,005).

## Madde 21: 3 tohum (devam, lr 1e-5)

Dice, eşik 0,5, global piksel; İslahiye'de yalnız geçerli pikseller. Precision ve recall yalnız İslahiye için (`scripts/islahiye_tani.py`).

| Model | Seçilen epoch / son epoch | İslahiye Dice | İslahiye precision | İslahiye recall | KATE val Dice | Çöküş |
|---|---|---|---|---|---|---|
| eski `post_best.pth` (başlangıç) | – | 0,0679 | 0,0367 | 0,4539 | **0,5428** | – |
| `bright_post_seed1.pth` | 27 / 37 | **0,1571** | 0,1085 | 0,2845 | 0,4723 | yok |
| `bright_post_seed2.pth` | 12 / 22 | 0,0567 | 0,0318 | 0,2650 | 0,4854 | yok |
| `bright_post_seed3.pth` | 35 / 40 | 0,1191 | 0,0758 | 0,2775 | 0,5078 | yok |
| Tohum ortalaması ± std | | 0,111 ± 0,051 | | | 0,488 ± 0,018 | |

İslahiye'de geçerli piksellerin %0,361'i enkaz (etiket 3).

## Yorum

1. **İslahiye'de iyileşme var ama tohuma bağlı.** Tohum 1 ve 3 eski modelin İslahiye Dice'ını yaklaşık ikiye katlıyor (0,068 → 0,157 / 0,119). Kazancın kaynağı precision: 0,037 → 0,108 / 0,076, yani yanlış alarm azalıyor. Recall 0,45'ten 0,28'e düşüyor. Tohum 2 erken durdu (12. epoch seçildi, 22'de bitti) ve eski modelden kötü. Seçim kuralı ortalamaya baktığı için, İslahiye'si daha yüksek olan 21. epoch'u (0,0789) seçmedi.
2. **KATE doğrulamada geri gidiş.** Üç tohumun hepsi KATE val'de eski modelin altında (0,47–0,51, eski 0,54). Model yeni veriye kayarken eski veri setindeki başarının bir kısmını kaybediyor.
3. **Mutlak düzey çok düşük.** En iyi İslahiye Dice'ı 0,157. Precision %11: tespit edilen piksellerin %89'u etikette enkaz değil. Olası nedenler (doğrulanmadı): BRIGHT "yıkılmış" etiketi bina tabanını çiziyor, enkaz ise yola ve avluya taşıyor; hizalama kayması; az sayıda enkaz pikseli.
4. **Asıl soru hâlâ cevapsız.** Model sahada enkazsız ve enkazlı görüntüyü ayırabiliyor mu? Bu, resim onayından sonra madde 22 ile ölçülecek.

## Ek (2026-12-23): tohum 2 tam eğitim, "daha uzun eğitim sorunu çözüyor mu?"

Eski tohum 2, `--sabir 10` yüzünden 22. epochta durmuştu (en iyi epoch 12). Aynı ayarlarla, ama
`--sabir 40 --epochs 40 --etiket uzun` ile yeniden eğitildi:
`checkpoints/bright_post_uzun_seed2.pth`, günlük `logs/train_bright_uzun_seed2.csv`.

- **Çalışma aynı başladı.** İlk 22 epoch eski çalışmayla birebir aynı.
- **Seçim:** en iyi seçim puanı 37. epochta (0,3204; 34. epoch da 0,3204'e çok yakın).
- **Çöküş:** yok.
- **Ölçüm:** yalnız İslahiye ve KATE val, `scripts.teshis`, eşik 0,5.
- **Yanlış alarm:** etiketi 0 (bina dışı) ya da 1 (sağlam) olup p > 0,5 olan piksel.
- **Sahne dışı Dice:** eşik bir sahnede seçilip diğer iki sahnede ölçüldü.

| Model | Seçilen / son epoch | İslahiye Dice | P / R | Sahne dışı Dice | KATE val Dice | Yanlış alarm px | Bina dışı yanlış alarm px | Bina dışı piksellerin işaretlenen oranı |
|---|---|---|---|---|---|---|---|---|
| `post_best` (başlangıç) | – | 0,068 | 0,037 / 0,454 | 0,100–0,134 | 0,543 | 5.521.737 | 5.366.494 | %4,67 |
| tohum 1 | 27 / 37 | 0,157 | 0,108 / 0,285 | 0,132–0,152 | 0,472 | 1.083.855 | 1.024.736 | %0,89 |
| tohum 2 (erken durdu) | 12 / 22 | 0,057 | 0,032 / 0,265 | 0,051–0,079 | 0,485 | 3.745.759 | 3.684.626 | %3,20 |
| **tohum 2 uzun** | 37 / 40 | **0,136** | 0,085 / 0,334 | **0,142–0,176** | **0,505** | 1.666.353 | 1.594.125 | %1,39 |
| tohum 3 | 35 / 40 | 0,119 | 0,076 / 0,278 | 0,106–0,140 | 0,508 | 1.568.722 | 1.531.287 | %1,33 |
| d1 (yalnız xBD, önce+sonra; karşılaştırma için) | – | 0,382 | 0,786 / 0,252 | 0,247–0,466 | – | 31.771 | 21.296 | %0,02 |

Tohum 1, 2 uzun ve 3'ün ortalaması ± std: İslahiye 0,137 ± 0,019, KATE val 0,495 ± 0,020. Önceki üç tohumda
bu değerler 0,111 ± 0,051 ve 0,488 ± 0,018 idi.

**Cevap: tohum 2'nin erken durma sorununu çözüyor, asıl sorunu çözmüyor.**

**Çözdüğü:**
- Tohum 2'nin İslahiye Dice'ı 0,057'den 0,136'ya, sahne dışı Dice'ı 0,05–0,08'den 0,14–0,18'e çıktı. KATE val
  0,485'ten 0,505'e yükseldi.
- Bina dışı yanlış alarm 3,68 milyondan 1,59 milyon piksele indi (%57 azalma).
- Tohum 2 artık tohum 1 ve 3 ile aynı düzeyde, tohumlar arası dağılım daraldı (std 0,051'den 0,019'a). Eski
  tohum 2'nin zayıflığı büyük ölçüde fazla erken durmadan geliyordu.

**Çözmediği:**
- Precision 0,085'te kaldı; işaretlenen enkaz piksellerinin yaklaşık %91'i yanlış.
- Bina dışı yanlış alarm hâlâ d1'in yaklaşık 75 katı (1.594.125'e karşı 21.296). Yanlış alarmların %95,7'si
  bina dışında.
- En iyi U-Net (0,157) ile d1 (0,382) arasındaki fark yerinde duruyor.
- Epoch başına İslahiye Dice 23–40. epochlar arasında 0,071 ile 0,137 arasında zıplıyor. Seçilen değer 40 epoch
  içinden aynı İslahiye verisiyle seçildiği için biraz iyimser; sahne dışı değerler daha güvenilir.

`docs/ADIM6_TESHIS.md`'deki öneri (önce+sonra değişim modeli) değişmiyor.

## Dosyalar

- Modeller (git dışı): `checkpoints/bright_post_seed{1,2,3}.pth`, denemeler `checkpoints/bright_post_deneme_{sifir,devam}_seed1.pth`.
- Günlükler: `logs/train_bright_seed{1,2,3}.csv/.out`, `logs/train_bright_deneme_*`, `logs/islahiye_tani_tohumlar.out`, `logs/kate_val_post_best.out`.

## Sırada (resim onayından sonra)

- Madde 22: KATE test, Kahramanmaraş BRIGHT Dice/precision/recall (hizalama kaynağına göre ayrı), `negatif_kontrol.py` 2022-07-26 ve 2023-02-11. İkinci enkazsız tarih yok.
- Etiketler kaymış çıkarsa: sıfırdan/devam seçimi dahil yeniden.
