# Adım 6d: Temiz eğitim (xBD + BRIGHT, K-12)

**Sonuç: önceden yazılan ölçüt geçti, "yeterli".** Üç tohumun sahne dışı Dice ortalaması 0,408 (sınır 0,334), en düşük tohum 0,398 (sınır 0,25). Kahramanmaraş, Adıyaman ve enkazsız kontroller **ölçülmedi**; bunlar bu adımdan sonra ölçüldü (`docs/ACIKLAMA_ADIM_6E.md`). Varsayılan model K-18 ile `temiz_seed1` oldu.

## Ne yapıldı

- **Model:** ImageNet ön eğitimli ResNet-34 gövdeli U-Net, yalnız deprem sonrası görüntü (`dr/temiz_model.py`, 24 milyon parametre). Projenin eski ağırlıkları yüklenmedi.
- **Veri:** BRIGHT-Maxar 0,55 (Antakya, Osmaniye, Gaziantep; 484 karo, 119 enkazlı) ve xBD 0,45 (binası olan 2241 karo, 897 enkazlı). KATE-CD ve EBD yok.
- **Eğitim:** 3 tohum, 40 epoch × 2000 örnek, lr 1e-4 (gövde 1e-5), kosinüs. Tohum başına 20 dakika. Çöküş yok. Betik `scripts/train_temiz.py`.
- **Kayıp:** yalnız bina pikselleri ve 3 m çevresinde.
- **Süzgeç:** tespitler Microsoft bina haritasının dışında silinir.
- **Ölçüm:** İslahiye, 125 karo, 3 sahne, 80 enkaz binası (`scripts/temiz_olc.py`, bütün tablolar `logs/temiz_rapor.md`).

| Tohum | Seçilen epoch | Sahne dışı Dice | Ölçüt |
|---|---|---|---|
| 1 | 16 | 0,427 | ≥ 0,25 ✓ |
| 2 | 13 | 0,399 | ≥ 0,25 ✓ |
| 3 | 6 | 0,398 | ≥ 0,25 ✓ |
| **Ortalama** | | **0,408** | ≥ 0,334 ✓ |

## Karşılaştırma (İslahiye)

Dice, P, R ve bina P/R eşik 0,5'te; süzgeçte pay 3 m. "Sahne dışı": pay ve eşik bir sahnede seçilip diğer ikisinde ölçüldü.

**Microsoft süzgeciyle**

| Model | Dice | P | R | **Sahne dışı Dice** | Bina P | Bina R |
|---|---|---|---|---|---|---|
| **temiz** (3 tohum) | 0,428 ± 0,010 | 0,419 ± 0,022 | 0,439 ± 0,014 | **0,408 ± 0,016** | 0,708 ± 0,070 | 0,404 ± 0,019 |
| post_best (Kahramanmaraş'ı gördü) | 0,369 | 0,357 | 0,381 | 0,334 | 0,758 | 0,312 |
| bright_post (Kahramanmaraş ve İslahiye'yi gördü; 3 tohum) | 0,322 ± 0,019 | 0,466 ± 0,031 | 0,248 ± 0,029 | 0,343 ± 0,007 | 0,691 ± 0,045 | 0,150 ± 0,045 |
| d1 (dış proje, yalnız xBD, önce+sonra) | 0,339 | 0,852 | 0,212 | 0,429 | 0,846 | 0,138 |

**Süzgeçsiz**

| Model | Dice | P | R | Sahne dışı Dice | Bina P | Bina R |
|---|---|---|---|---|---|---|
| temiz | 0,023 ± 0,004 | 0,012 ± 0,002 | 0,509 ± 0,017 | 0,088 ± 0,025 | 0,467 ± 0,042 | 0,475 ± 0,012 |
| post_best | 0,068 | 0,037 | 0,454 | 0,118 | 0,493 | 0,412 |
| bright_post | 0,137 ± 0,019 | 0,090 ± 0,017 | 0,299 ± 0,031 | 0,141 ± 0,020 | 0,675 ± 0,109 | 0,192 ± 0,051 |
| d1 | 0,382 | 0,786 | 0,252 | 0,373 | 0,773 | 0,212 |

`bright_post` satırında tohum 1, uzun tohum 2 ve tohum 3 var. ± örneklem standart sapmasıdır.

**Süzgecin sildiği gerçek enkaz binaları** (80 binadan; eşik 0,5, pay 3 m)

| Model | Süzgeçsiz bulunan | Süzgeçli bulunan | Süzgecin sildiği |
|---|---|---|---|
| temiz tohum 1 / 2 / 3 | 37 / 38 / 39 | 31 / 34 / 32 | 6 / 4 / 7 |
| post_best | 33 | 25 | 8 |
| bright_post tohum 1 / 2 uzun / 3 | 11 / 19 / 16 | 9 / 16 / 11 | 2 / 3 / 5 |
| d1 | 17 | 11 | 6 |

## Neden böyle çıktı

- **Süzgeçsiz temiz model kullanılamaz (Dice 0,023).** Kayıp bina dışında sıfır olduğu için model tarla ve ağaçta ne diyeceğini hiç öğrenmedi. Bu bilinçli bir seçim: model yalnız Microsoft süzgeciyle birlikte kullanılmalı.
- **Kazanç recall'da.** Süzgeçli 80 enkaz binasının 31–34'ünü buluyor; post_best 25, d1 11.
- **Tohumlar yakın** (0,398–0,427).

## Sınırlar

1. **Epoch seçimi İslahiye'de yapıldı**, post_best'inki değil. Bu yeni modellere küçük bir avantaj verir. Büyüklüğü: seçimde kullanılan ölçüde seçilen epoch'lar 0,409, 5–40. epoch'ların ortalaması 0,399; fark yaklaşık 0,01. Ölçütteki fark ise 0,074.
2. **Yalnız 80 enkaz binası var** ve hepsi tek ilçede. d1 ile temiz arasındaki sahne dışı fark (0,429 ve 0,408) bu veriyle ayırt edilemez.
3. **Enkaz binalarının yarısından çoğu kaçırılıyor** (bina recall 0,40). Sistem "enkaz görmedim" derken "enkaz yok" dememeli.
4. **Doğru eşik sahneye göre çok değişiyor** (0,10–0,90). Son ölçümün eşiği önceden sabitlenmeli.
5. **xBD'de deprem az.** Yıkılmış örneklerin çoğu kasırga, yangın ve tsunami. Künyedeki `gsd` piksel boyu değil; gerçek boy (0,447–0,499 m) etiketlerden ölçüldü.
6. **Lisans:** xBD CC BY-NC-SA, BRIGHT'ın Maxar görüntüleri CC BY-NC. Model ticari kullanılamaz.

## İkinci eğitim neden yapılmadı

Kural "yalnız birinci yetersizse" diyordu; birinci yeterli. HOTOSM karoları hazır bekliyor (`docs/HOTOSM_HAZIRLIK.md`, 437 yıkık bina, yalnız Nurdağı).
