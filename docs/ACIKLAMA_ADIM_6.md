# Adım 6: Modeli Türkiye verisiyle yeniden eğitmek (EBD + zor negatifler)

**Sonuç: KISMİ. Eğitim yapıldı ve ölçüldü, ama kabul ölçütü tutmadı. Varsayılan model bu adımda eski `post_best.pth` olarak kaldı.** (Bugünkü varsayılan: `temiz_seed1` + Microsoft süzgeci, K-18. Adım 6 sonradan bitti: `docs/ACIKLAMA_ADIM_6E.md`.)

## Ne yapıldı

- `scripts/train_ebd.py` (yeni): 3 kanallı U-Net sıfırdan eğitildi; 3 tohum (1, 2, 3) sırayla çalıştı, her biri yaklaşık 1 saat sürdü (RTX 5000 Ada).
  - Çıktılar `checkpoints/ebd_post_seed{1,2,3}.pth`. Eski checkpoint'lerin üzerine yazılmadı; betik `ebd_` ile başlamayan çıktı adını reddediyor.
  - Günlükler `logs/train_ebd_seed{N}.csv` ve `.out`.
- `scripts/model_karsilastir.py`: KATE-CD test için Dice/IoU/Precision/Recall (eşik 0,5), EBD test Dice ve negatif kontrol. Çıktı: `outputs/model_karsilastir.csv`.
- `scripts/negatif_kontrol.py`: Aynı model ve aynı eşikle enkazsız 2022-07-26 ve enkazlı 2023-02-11 Maxar görüntülerinde tespit sayılarını karşılaştırır.

## Veri ve neden böyle seçildi

| Havuz | Örnek | Pozitif piksel | Örnekleme ağırlığı | Neden |
|---|---|---|---|---|
| KATE-CD post | 404 | %3,669 | 0,30 | Eski modelin verisi; karşılaştırma temeli |
| EBD post (Türkiye 2023) | 657 | %0,314 | 0,30 | Aynı depremden, Türkiye yapı tipi |
| EBD pre | 657 | 0 | 0,15 | Aynı yerin depremden önceki hâli; "sağlam bina = hasar değil" |
| KATE-CD pre | 404 | 0 | 0,10 | Aynı amaç |
| Maxar pre, Kilis | 1134 kırpma | 0 | 0,15 | **Zor negatif**: test görüntüsüyle aynı uydu ve aynı çözünürlük, ama hasarsız |

- **EBD etiket eşlemesi:** EBD maskeleri xBD ölçeğini kullanıyor (1 hasarsız, 2 az hasarlı, 3 büyük hasarlı, 4 yıkılmış). Pozitif = 3 ve 4 alındı, çünkü rotayı etkileyen şey yola enkaz düşürebilen ağır hasar. Az hasar (2) pozitif sayılsaydı sıva çatlağı gibi yolu etkilemeyen durumlar da "hasar" olurdu.
- **Zor negatif fikri:** Eski model enkazsız 2022 görüntüsünde 84 tespit verdi, yani Maxar dokusunu (gölge, çatı, toprak) hasar sandı. Aynı uydudan hasarsız örnek göstermek bu hatayı düzeltmeyi amaçladı. Kilis parçaları test bölgesinden yaklaşık 100 km uzakta (boylam 36,98–37,21; enlem 36,58–36,76), yani test görüntüsü eğitime sızmıyor. Kesin çekim tarihleri **doğrulanmadı**.
- **Kayıp, BCE + Dice:** BCE her pikseli ayrı cezalandırır. Dice ise az sayıdaki pozitif pikselin örtüşmesine bakar. Pozitif oranı %0,3–3,7 gibi çok küçük olduğundan, yalnız BCE kullanılsaydı model "her yer sağlam" demeye itilirdi.
  - Dice kaybı = 1 − (2·|P∩Y| + 1) / (|P| + |Y| + 1).
- **Artırma:** çevirme, 90° döndürme, ölçek 0,8–1,25, renk/doygunluk/kontrast/kanal kayması/gamma, bulanıklık. Amaç farklı uydu ve ışık koşullarına dayanıklılık.
- **Model seçimi:** KATE val kaybı ile EBD test kaybının ortalaması en küçük olan epoch kaydedildi. 40 epoch, epoch başına 2000 örnek, batch 8, lr 1e-4, AMP.

## Sonuçlar (`outputs/model_karsilastir.csv`, eşik 0,5)

| Model | KATE Dice | IoU | Precision | Recall | EBD Dice | 2022 tespit (güçlü) | 2023-02-11 tespit (güçlü) | Ölçüt |
|---|---|---|---|---|---|---|---|---|
| eski `post_best.pth` | **0,4898** | 0,3243 | 0,6289 | 0,4010 | 0,0127 | 84 (17) | 69 (11) | KALDI |
| ebd seed 1 | 0,2374 | 0,1347 | 0,2992 | 0,1968 | 0,0000 | 0 (0) | 0 (0) | KALDI |
| ebd seed 2 | 0,2556 | 0,1465 | 0,3905 | 0,1900 | 0,0000 | 0 (0) | 0 (0) | KALDI |
| ebd seed 3 | 0,3802 | 0,2347 | 0,3686 | 0,3925 | 0,0000 | 0 (0) | 0 (0) | KALDI |

Ölçüt: güçlü(2022) < 0,5 × güçlü(2023-02-11). Yeni modellerde 0 < 0 sağlanmıyor, eski modelde 17 < 5,5 sağlanmıyor.

Maxar görüntülerindeki olasılık dağılımı (ek ölçüm):

| Model | Görüntü | En büyük olasılık | >0,2 piksel | >0,5 piksel |
|---|---|---|---|---|
| eski | 2022 | 0,999 | %3,232 | %0,852 |
| eski | 2023-02-11 | 0,958 | %2,853 | %0,684 |
| ebd seed 1/2/3 | ikisi de | 0,000 | %0 | %0 |

## Neden başarısız oldu (yorum)

1. **Kısayol öğrenme (alan sınıflandırma).** Eğitimde Maxar görüntüleri yalnızca negatif olarak vardı. Model "hasar nedir?" sorusunu öğrenmek yerine daha kolay bir kural buldu: "Maxar görünümündeyse 0 de." Bu yüzden enkazlı 2023 görüntüsünde de olasılık 0,000. Yanlış alarm sıfırlandı ama gerçek hasar da kayboldu; model işe yaramaz hâle geldi.
2. **Çöküş ve seçim kuralı.** Üç tohumda da aynı desen görüldü. Yaklaşık 25. epoch'a kadar model öğreniyor. Sonra kayıp birden düşüyor ve Dice 0'a iniyor: model her yere "hasarsız" demeye başlıyor.

   | Tohum | En yüksek KATE val Dice | En yüksek EBD val Dice |
   |---|---|---|
   | 1 | 0,439 (ep 25) | 0,084 (ep 24) |
   | 2 | 0,430 (ep 18) | 0,086 (ep 25) |
   | 3 | 0,432 (ep 21) | 0,074 (ep 24) |

   EBD'de pozitif piksel çok az (%0,3) olduğu için "hiçbir şey deme" çözümünün EBD kaybı küçük çıkıyor: ep 28'de 1,01'den 0,28'e düştü. Kayıp ortalamasına dayalı seçim kuralı bu çöküşü ödüllendirdi. Kaydedilen epoch'lar: seed 1 → 39, seed 2 → 37, seed 3 → 36.
3. **EBD'de öğrenme zayıf.** Eski model de EBD testinde Dice 0,0127 alıyor; yeni modeller en iyi anlarında bile 0,09'u geçmedi. EBD karoları ile KATE-CD arasında çözünürlük ve etiket tarzı farkı büyük. Bu farkın nedeni **doğrulanmadı**.

## Alternatifler (gelecek çalışma)

- Seçim kuralını kayıp yerine Dice'a çevirmek. Bu, çöküşü kaydetmezdi; günlüklerde ep 18–25 arası daha iyi görünüyor, ama o ağırlıklar kaydedilmedi.
- Maxar'dan **pozitif** örnek de eklemek: 2023-02-11 görüntüsünden elle etiketlenmiş birkaç enkaz. Böylece "Maxar = 0" kısayolu kapanır. Bunun için elle etiket gerekiyor.
- Zor negatif ağırlığını düşürmek (0,15 → 0,05) veya negatifleri yalnızca son epoch'larda eklemek.
- Değerlendirme eşiğini her model için doğrulama setinde ayarlamak. Görev aynı eşiği (0,5) istediği için burada yapılmadı.
- Değişim tespiti: Önce/sonra görüntüyü birlikte veren 6 kanallı model. Eski V3'te denenmişti, burada kapsam dışı bırakıldı.

## Sınırlamalar

- Negatif kontrol yalnız iki görüntüye dayanıyor. Güçlü/zayıf sınıflaması `dr/georef.classify` kuralıyla yapıldı.
- Kilis Maxar pre parçalarının kesin tarihi doğrulanmadı.
- Her tohum yaklaşık 1 saat sürdü; zaman nedeniyle tek bir ayar denendi, hiperparametre taraması yapılmadı.
- GPU belleği (16 GB) iki eğitimi aynı anda kaldırmadı, eğitimler sırayla çalıştırıldı.

## Savunmada anlatılacak ders

Yanlış alarmı azaltmak için tek bir alandan (aynı uydu) yalnızca negatif örnek vermek tehlikeli. Model hasarı değil, görüntünün **kaynağını** öğreniyor. Negatif kontrol testi tam da bu tür hataları yakalamak için var: KATE Dice'ı tek başına bakılsa 0,38 ile "fena değil" görünürdü, ama gerçek sahada model kör.
