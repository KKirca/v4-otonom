# Adım 6c (ara rapor): BRIGHT ile yeniden eğitim, 3 tohum

**Durum: madde 20 ve 21 bitti, madde 22 yapılmadı.** Etiket resmi (`outputs/bright_kontrol.png`) onaylanana kadar Kahramanmaraş, KATE test, `negatif_kontrol.py` ve `inputs/` Maxar görüntüleri kullanılmadı. Bu yüzden **Adım 6 ölçütü (enkazsız görüntüde açıkça daha az tespit) henüz ölçülmedi.** Sonuçlar adaydır: Eğitim, resim onaylanmadan önce Yusuf ve Kuzey'in kararıyla başladı (DURUM.md, 2026-12-23).

Varsayılan model değişmedi: `dr/infer.load_model` hâlâ `checkpoints/post_best.pth`.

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

## Dosyalar

- Modeller (git dışı): `checkpoints/bright_post_seed{1,2,3}.pth`, denemeler `checkpoints/bright_post_deneme_{sifir,devam}_seed1.pth`.
- Günlükler: `logs/train_bright_seed{1,2,3}.csv/.out`, `logs/train_bright_deneme_*`, `logs/islahiye_tani_tohumlar.out`, `logs/kate_val_post_best.out`.

## Sırada (resim onayından sonra)

- Madde 22: KATE test, Kahramanmaraş BRIGHT Dice/precision/recall (hizalama kaynağına göre ayrı), `negatif_kontrol.py` 2022-07-26 ve 2023-02-11. İkinci enkazsız tarih yok.
- Etiketler kaymış çıkarsa: sıfırdan/devam seçimi dahil yeniden.
