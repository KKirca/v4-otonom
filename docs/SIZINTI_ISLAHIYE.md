# Eğitim karolarından İslahiye'ye düşen var mı?

Tarih: 2026-12-23. Dal: `sizinti-islahiye`. Model çalıştırılmadı.

| Veri seti | Alan | Sonuç |
|---|---|---|
| **EBD** (944 karo) | İslahiye | **162 karo İslahiye'de.** 142'si BRIGHT'ın İslahiye karolarına biniyor |
| KATE-CD (486 karo) | İslahiye | Eşleşme bulunmadı (0 karo) |
| EBD (944 karo) | Kahramanmaraş kutusu | Eşleşme bulunmadı (0 karo) |

**Ne yapmalı:** BRIGHT'ın İslahiye karoları test ya da doğrulama için kullanılacaksa, EBD'nin bu 162 karosu eğitime girmemeli. EBD'nin büyük hasar + yıkık (sınıf 3–4) piksellerinin %23'ü bu karolarda.

Karo karo sonuç: `docs/sizinti_islahiye.csv`. `islahiyede = evet` satırları çıkarılacak karolardır. `path` = resim dosya adı. EBD'de "sonra" dosyası yazıldı; aynı numaralı `_pre_disaster.png` ve `masks/` içindeki iki dosya da aynı yerdir.

> **Dosya adındaki sayı sıra numarası değildir.** `train_218.png` veri setinde 132. sırada, 218. sıradaki dosya `train_296.png` (sıralar 0'dan sayılır). Karo çıkarırken `path` ile eşleştirin. Önceki listelerdeki (`docs/sizinti_kate.csv`, `docs/sizinti_kate_maras_kutu.csv`) `karo` sütunu da dosya adıdır, yalnız `.png` uzantısı yazılmamış.

## Alan ve görüntü (İslahiye)

- quake-damage-tr deposunun `results/split/tiles.csv` dosyasında bu üç çekime ait 125 BRIGHT karosu var: 12,3 km².
- Arama alanı bu karoların sınır kutusu + 300 m pay, yaklaşık 5,1 × 5,2 km. Üç çekim de alanın tamamını kaplıyor.
- Çekimler: `1040010082698700` (7 Şubat 2023), `1050050044DE7E00` (7 Şubat), `1040010083278E00` (13 Şubat). Yalnız bu pencere okundu, `inputs/kontrol/islahiye/` içinde 279 MB (git dışı, Maxar CC BY-NC 4.0).

## KATE-CD: yöntem sınaması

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

## KATE-CD: gözle kontrol

- **En güçlü 16 aday** (37,6–45,6 puan) önce, sonra ve üç çekimle yan yana çizildi. Hiçbiri aynı yer değil: karodaki şehir dokusu, bulunan yerde tarla ya da başka bir sokak düzeni. En güçlü beşi: `test_36.png`, `train_20.png`, `train_390.png`, `train_327.png`, `val_37.png`.
- **En zayıf 6 karo** (14,8–17,0) da çizildi, onlar da farklı yer.
- Aradaki karolara tek tek bakılmadı.
- Resim: `outputs/sizinti_islahiye.png` (git'te yok).

## Sınırlar

- Sonuç yalnız bu 5,1 × 5,2 km için geçerli. İslahiye'nin dışındaki köyler aranmadı.
- KATE-CD'de karo piksel boyu 0,5 m ve kuzeye dönük kabul edildi. Bu, Kahramanmaraş ve Malatya'daki eşleşmelerden ölçülmüştü.
- "Bulunmadı" kesin kanıt değildir; ölçülen bulma gücü yüksek olduğu için güçlü bir işarettir.

## EBD

Kaynak: [figshare 25285009](https://doi.org/10.6084/m9.figshare.25285009), `EARTHQUAKE-TURKEY.zip` (932 MB, MD5 figshare'dekiyle aynı). Yusuf'un onayıyla indirildi: `~/veri_kesif/ebd/`. Git'te yok, açılmadı.

**Karoların yapısı (ölçüldü).** Piksel boyu 0,507 m, yön kuzey. EBD, her Maxar paftasını (5312,5 m) köşesinden başlayarak 259,1 m'lik karolara bölmüş. Bir bölümde ızgara 72 m kaymış.

**İslahiye** (`python -m scripts.sizinti_ebd sift` ve `ara_islahiye`)
- SIFT 161 karo buldu: hepsi 8 ve üstü noktada, geri kalan bütün karolar en çok 4 noktada. Arada karo yok.
- 161 karonun hepsinde ölçek 0,50–0,51 m, açı en çok 0,6°. Yoğun yöntem 149'unu aynı yerde buldu.
- `1050050044DE7E00` (7 Şubat) sahnesinde 400–500 nokta uyuşuyor. EBD'nin "sonra" görüntüsü bu alanda büyük olasılıkla bu çekim.
- **Gözle kontrol:** En güçlü 4 ve en zayıf 20 SIFT eşleşmesinin hepsi doğru. Yalnız yoğun yöntemin bulduğu 16 adaydan biri doğru (`EARTHQUAKE-TURKEY_013579`), 15'i yanlış. Toplam 161 + 1 = 162. Resim: `outputs/sizinti_ebd_islahiye.png` (git'te yok).
- Pencerenin dışında kalan İslahiye karoları sayılmadı, yani EBD'de ilçenin çevresinden başka karolar da olabilir.

**Kahramanmaraş kutusu** (36.85–37.00 / 37.50–37.65; `ara_maras`, `dogrula`)
- KATE-CD taramasındaki dört çekim kullanıldı (8, 11, 11 ve 28 Şubat); her biri kutunun %57–89'unu kaplıyor.
- Yoğun yöntem 578 karo için 1213 aday yer verdi. Yalnız 7'si EBD ızgarasına oturuyor ve hepsi düşük puanlı (35–44). İslahiye'de 70 puan üstü 133 karonun 98'i oturuyordu.
- 1213 adayın hepsi SIFT ile de karşılaştırıldı (2298 pencere): en yükseği 3 nokta, eşik 8.
- **Gözle kontrol:** En güçlü 9, ızgaraya oturan 7 ve en zayıf 4 aday çizildi, hiçbiri aynı yer değil. En yüksek puanlar (80–107) kutunun kenarında ya da siyah bölgeli karolarda çıkan yanlış eşleşmeler. Resim: `outputs/sizinti_ebd_maras.png` (git'te yok).
- Hiçbir çekimin kaplamadığı yerler aranamadı.

**Eğitim listesinde kaçı var?** (2026-12-24, dosya adıyla eşleştirildi; sıra numarası kullanılmadı)

| `data/splits` listesi | İslahiye'deki 162 karodan |
|---|---|
| `ebd_tr_egitim_karolar.txt` (657 karo) | **120** |
| `ebd_tr_test_karolar.txt` | 18 |
| ikisinde de yok | 24 |

`scripts/train_bright.py` ve `scripts/train_ebd.py` EBD'yi bu eğitim listesinden okuyor. Yani `ebd_post` ve `bright_post` modelleri 120 İslahiye karosunu etiketiyle gördü.

## Dosyalar

`scripts/sizinti_islahiye.py` ve `scripts/sizinti_ebd.py` (yeni), `tests/test_sizinti_islahiye.py` (yeni), `scripts/sizinti_yogun.py` (`kutu` işlevine alan, çekim, karo ve piksel boyu seçeneği eklendi; varsayılan davranış aynı).
