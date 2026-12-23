# Eğitim karolarından İslahiye'ye düşen var mı?

Tarih: 2026-12-23. Dal: `sizinti-islahiye`. Model çalıştırılmadı.

| Veri seti | Alan | Sonuç |
|---|---|---|
| KATE-CD (486 karo) | İslahiye | **Eşleşme bulunmadı (0 karo)** |
| EBD | İslahiye | Bakılamadı, bu laptopta yok |
| EBD | Kahramanmaraş kutusu | Bakılamadı, bu laptopta yok |

Karo karo sonuç: `docs/sizinti_islahiye.csv` (`path` = resim dosya adı).

> **Dosya adındaki sayı sıra numarası değildir.** `train_218.png` veri setinde 132. sırada, 218. sıradaki dosya `train_296.png` (sıralar 0'dan sayılır). Karo çıkarırken `path` ile eşleştirin. Önceki listelerdeki (`docs/sizinti_kate.csv`, `docs/sizinti_kate_maras_kutu.csv`) `karo` sütunu da dosya adıdır, yalnız `.png` uzantısı yazılmamış.

## Alan ve görüntü

- quake-damage-tr deposunun `results/split/tiles.csv` dosyasında bu üç çekime ait 125 BRIGHT karosu var: 12,3 km².
- Arama alanı bu karoların sınır kutusu + 300 m pay, yaklaşık 5,1 × 5,2 km. Üç çekim de alanın tamamını kaplıyor.
- Çekimler: `1040010082698700` (7 Şubat 2023), `1050050044DE7E00` (7 Şubat), `1040010083278E00` (13 Şubat). Yalnız bu pencere okundu, `inputs/kontrol/islahiye/` içinde 279 MB (git dışı, Maxar CC BY-NC 4.0).

## Yöntem sınaması

**Yoğun eşleme** (`sizinti_yogun.py`), `python -m scripts.sizinti_islahiye sina`: Bu görüntülerden kesilen 60 sahte karo, kendi çekiminde 60/60, öteki iki çekimde 114/120 doğru yerde bulundu. Bu sınama kolaydır: aralarında en çok 6 gün var, KATE'nin önce görüntüleri ise başka mevsimden.

Bu yüzden gerçek karolarla da ölçüldü:

| Karo grubu | Puan (6 arama toplamı) |
|---|---|
| Kahramanmaraş'taki gerçek eşleşmeler, üç çekimle | en küçük 42–46, ortanca 75–90 |
| Yeri bilinen 147 karo, İslahiye'de (hepsi yanlış olmalı) | ortanca 29, en büyük 37,8 |
| Yeri bilinmeyen 339 karo, İslahiye'de | en büyük 45,6; yalnız 5 karo 40 üstü |

Kahramanmaraş satırı biraz iyimser: o karolar aynı yöntemle bulunmuştu.

**SIFT** (`sizinti_kontrol.py`), `python -m scripts.sizinti_islahiye sift`:
KATE-CD'nin hiçbir karosu eşiği (8 uyumlu nokta) geçmedi, en yükseği 3 nokta. Aynı koşuda aranan 30 sahte karo kendi çekiminde 30/30, öteki çekimlerde 58/60 bulundu. Süre için 0,61 m çözünürlükte çalıştı (gece kullanılan 0,305 m yaklaşık 100 dakika sürecekti). SIFT mevsim değişince zayıflar; asıl kanıt yoğun eşlemedir.

## Gözle kontrol

- **En güçlü 16 aday** (37,6–45,6 puan) önce, sonra ve üç çekimle yan yana çizildi. Hiçbiri aynı yer değil: karodaki şehir dokusu, bulunan yerde tarla ya da başka bir sokak düzeni. En güçlü beşi: `test_36.png`, `train_20.png`, `train_390.png`, `train_327.png`, `val_37.png`.
- **En zayıf 6 karo** (14,8–17,0) da çizildi, onlar da farklı yer.
- Aradaki karolara tek tek bakılmadı.
- Resim: `outputs/sizinti_islahiye.png` (git'te yok).

## Sınırlar

- Sonuç yalnız bu 5,1 × 5,2 km için geçerli. İslahiye'nin dışındaki köyler aranmadı.
- Karo piksel boyu 0,5 m ve kuzeye dönük kabul edildi. Bu, Kahramanmaraş ve Malatya'daki eşleşmelerden ölçülmüştü.
- "Bulunmadı" kesin kanıt değildir; ölçülen bulma gücü yüksek olduğu için güçlü bir işarettir.

## EBD

- Kaynak: [figshare 25285009](https://doi.org/10.6084/m9.figshare.25285009). Tamamı 14,5 GB, ama Türkiye bölümü ayrı dosya: `EARTHQUAKE-TURKEY.zip`, **932 MB** (figshare API). 944 görüntü çifti.
- Boyut Yusuf'a soruldu, indirilmedi. Onay gelirse İslahiye ve Kahramanmaraş kutusu aynı yöntemle aranır.
- EBD'nin konum bilgisi ve piksel boyu yayımlanmamış ([TACO sürümünün açıklaması](https://huggingface.co/datasets/isp-uv-es/ebd-taco)). Bu yüzden önce piksel boyunun ölçülmesi gerekir.

## Dosyalar

`scripts/sizinti_islahiye.py` (yeni), `tests/test_sizinti_islahiye.py` (yeni), `scripts/sizinti_yogun.py` (`kutu` işlevine alan, çekim ve karo seçeneği eklendi; varsayılan davranış aynı).
