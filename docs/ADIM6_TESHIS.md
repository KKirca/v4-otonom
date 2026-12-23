# Adım 6 teşhis (eğitim yok) — 2026-12-23

> **Sonradan eklenen not (2026-12-24):** EBD'nin 162 karosu İslahiye'de; 142'si BRIGHT'ın İslahiye karolarına biniyor (`docs/SIZINTI_ISLAHIYE.md`). `bright_post` modelleri EBD ile de eğitildiği için tohum 1, 2, 3 ve uzun tohum 2'nin İslahiye Dice'ı (0,157 / 0,057 / 0,119 / 0,136) **bağımsız ölçüm değildir**. `post_best` (0,068) EBD görmedi; onun İslahiye değeri bu sızıntıdan etkilenmez.

Kontrol resmi (`outputs/bright_kontrol.png`) 2026-12-23'te onaylandı. Bu teşhiste yeni eğitim yapılmadı.
Kullanılanlar **yalnız İslahiye** (125 karo) ve **KATE doğrulama**. Kahramanmaraş, KATE test,
`negatif_kontrol.py` ve `inputs/` görüntüleri son modele kadar kapalı; bunlara dokunulmadı. Tek istisna 6.
maddedeki künye (metadata) okuması: orada piksel okunmadı, model çalıştırılmadı.

Modeller: `post_best` (eski varsayılan), `bright_post_seed1/2/3` (6c), `d1_xbd_zero_shot.onnx`. Sonuncusu dış
projenin yalnız xBD ile eğitilmiş modeli: Türkiye görmedi, girdi olarak önce ve sonra görüntüsünü birlikte alıyor.
Dış projenin GitHub sürümünden indirildi, SHA-256 dış projenin indirme betiğiyle doğrulandı. d3 modeli
indirilmedi ve kullanılmadı.

Ölçüm (`dr/teshis.py`):
- **Piksel Dice:** pozitif = etiket 3 (enkaz), negatif = 0 ve 1. Etiket 2 (hasarlı) ve Maxar'ın kapsamadığı
  pikseller sayılmaz. Tahmin `p > eşik`.
- **d1'de olasılık:** 4 sınıflı softmax'ın "destroyed" sınıfı.
- **Doğrulama:** 0,5 eşiğindeki sayılar 6c'deki değerleri birebir verdi (0,1571 / 0,0567 / 0,1191 / 0,0679;
  KATE 0,4723 / 0,4854 / 0,5078 / 0,5428).

Betikler:
- `scripts/teshis.py`: U-Net ölçümü ve galeri.
- `scripts/teshis_d1.py`: `quakedmg` ortamında çalışır.
- `scripts/teshis_rapor.py`: tablolar.
- `scripts/teshis_envanter.py`: envanter.

Günlükler `logs/teshis*.out` ve `logs/teshis_rapor.md`. Tam eşik taraması `outputs/teshis/esik_taramasi.csv`.

## Islahiye sahneleri

| sahne (catalog_id) | tarih | bakis acisi (off-nadir, °) | karo | enkazli karo | gecerli piksellerde enkaz |
|---|---|---|---|---|---|
| 1040010082698700 | 2023-02-07 | 6,0–6,0 | 55 | 14 | %0,446 |
| 1050050044DE7E00 | 2023-02-07 | 23,1–23,1 | 38 | 11 | %0,332 |
| 1040010083278E00 | 2023-02-13 | 27,8–28,3 | 32 | 9 | %0,249 | 

## 1) Esik taramasi (0,10–0,95, adim 0,05)

Tam tarama: outputs/teshis/esik_taramasi.csv. 'sahne disi' satirinda esik bir sahnede secilip diger iki sahnede olculur. **iyimser** = esik ayni veride secilip olculdu.

| model | Isl. Dice @0,5 | P @0,5 | R @0,5 | sahne disi Dice (secilen sahne→esik) | sahne disi Dice (secilen sahne→esik) | sahne disi Dice (secilen sahne→esik) | Isl. en iyi (**iyimser**) | KATE val Dice @0,5 | KATE, Isl. esigiyle | KATE en iyi (**iyimser**) |
|---|---|---|---|---|---|---|---|---|---|---|
| post_best | 0,068 | 0,037 | 0,454 | 0,120 (…8700→0,95) | 0,134 (…7E00→0,95) | 0,100 (…8E00→0,90) | 0,123 @ 0,95 (P 0,094 / R 0,177) | 0,543 | 0,167 @ 0,95 | 0,568 @ 0,35 |
| bright_post_seed1 | 0,157 | 0,108 | 0,285 | 0,152 (…8700→0,25) | 0,132 (…7E00→0,90) | 0,146 (…8E00→0,65) | 0,165 @ 0,80 (P 0,145 / R 0,192) | 0,472 | 0,490 @ 0,80 | 0,490 @ 0,75 |
| bright_post_seed2 | 0,057 | 0,032 | 0,265 | 0,066 (…8700→0,70) | 0,079 (…7E00→0,90) | 0,051 (…8E00→0,90) | 0,070 @ 0,85 (P 0,047 / R 0,138) | 0,485 | 0,413 @ 0,85 | 0,486 @ 0,40 |
| bright_post_seed3 | 0,119 | 0,076 | 0,278 | 0,140 (…8700→0,55) | 0,113 (…7E00→0,95) | 0,106 (…8E00→0,70) | 0,140 @ 0,90 (P 0,122 / R 0,165) | 0,508 | 0,430 @ 0,90 | 0,508 @ 0,50 |
| d1_xbd_zero_shot | 0,382 | 0,786 | 0,252 | 0,404 (…8700→0,25) | 0,466 (…7E00→0,30) | 0,247 (…8E00→0,60) | 0,445 @ 0,30 (P 0,482 / R 0,414) | – | – | – | 

Sahne basina Dice @0,5 (P / R):

| model | …8700 (6,0°) | …7E00 (23,1°) | …8E00 (27,9°) |
|---|---|---|---|
| post_best | 0,065 (P 0,035 / R 0,530) | 0,053 (P 0,029 / R 0,326) | 0,132 (P 0,078 / R 0,422) |
| bright_post_seed1 | 0,144 (P 0,108 / R 0,214) | 0,138 (P 0,086 / R 0,358) | 0,244 (P 0,179 / R 0,386) |
| bright_post_seed2 | 0,059 (P 0,035 / R 0,189) | 0,041 (P 0,022 / R 0,358) | 0,123 (P 0,074 / R 0,351) |
| bright_post_seed3 | 0,096 (P 0,065 / R 0,182) | 0,102 (P 0,059 / R 0,392) | 0,302 (P 0,247 / R 0,390) |
| d1_xbd_zero_shot | 0,329 (P 0,834 / R 0,205) | 0,330 (P 0,826 / R 0,206) | 0,565 (P 0,708 / R 0,470) | 

## 2) Yanlis alarmlarin dagilimi (esik 0,5)

Yanlis alarm = etiketi 0 (bina disi) ya da 1 (saglam) olup p > 0,5 olan piksel. Hasarli (2) bina piksellerinde tahmin Dice'a girmez, ayrica gosterilir (yanlis alarm sayisina eklenmez).

| model | yanlis alarm px | bina disi payi | saglam bina payi | hasarli binada tahmin px | bina disi px'in isaretlenen orani | saglam px'in isaretlenen orani | hasarli px'in isaretlenen orani | enkaz px'in bulunan orani (recall) |
|---|---|---|---|---|---|---|---|---|
| post_best | 5,521,737 | %97,2 | %2,8 | 65,265 | %4,67 | %1,20 | %6,65 | %45,4 |
| bright_post_seed1 | 1,083,855 | %94,5 | %5,5 | 45,076 | %0,89 | %0,46 | %4,59 | %28,5 |
| bright_post_seed2 | 3,745,759 | %98,4 | %1,6 | 27,535 | %3,20 | %0,47 | %2,81 | %26,5 |
| bright_post_seed3 | 1,568,722 | %97,6 | %2,4 | 37,232 | %1,33 | %0,29 | %3,79 | %27,8 |
| d1_xbd_zero_shot | 31,771 | %67,0 | %33,0 | 31,783 | %0,02 | %0,08 | %3,24 | %25,2 | 

Sahneye (ve bakis acisina) gore yanlis alarm, esik 0,5 (px/km²: kapsanan alana gore yanlis alarm pikseli; alan 0,3052 m piksel boyuyla):

| model | …8700 (6,0°) | …7E00 (23,1°) | …8E00 (27,9°) |
|---|---|---|---|
| post_best | 3,707,728 px; 699,285 /km² bina disi %97 | 1,406,144 px; 384,751 /km² bina disi %98 | 407,865 px; 131,623 /km² bina disi %92 |
| bright_post_seed1 | 444,435 px; 83,821 /km² bina disi %91 | 493,675 px; 135,080 /km² bina disi %99 | 145,745 px; 47,034 /km² bina disi %90 |
| bright_post_seed2 | 1,321,310 px; 249,202 /km² bina disi %98 | 2,064,268 px; 564,828 /km² bina disi %99 | 360,181 px; 116,235 /km² bina disi %96 |
| bright_post_seed3 | 659,375 px; 124,359 /km² bina disi %97 | 811,584 px; 222,067 /km² bina disi %99 | 97,763 px; 31,549 /km² bina disi %86 |
| d1_xbd_zero_shot | 10,248 px; 1,933 /km² bina disi %74 | 5,590 px; 1,530 /km² bina disi %64 | 15,933 px; 5,142 /km² bina disi %64 | 

## 3) BRIGHT bina sinirlariyla maskeleme (UST SINIR) ve bina duzeyi

Tahmin BRIGHT bina maskesinin disinda sifirlanir. Gercek kullanimda bu sinirlar yok; OSM binalari gerekir. Bina = etiket>0 bileseni (4-komsu), sinif = cogunluk; bina 'enkaz' denir eger kapsanan piksellerinde ortalama p > esik. Alaninin yarisindan azi Maxar goruntusunde olan binalar cikarildi.

Bina sayisi: toplam 4448, kapsamasi yeterli 4365 (saglam 4092, hasarli 193, enkaz 80).

| model | maskeli piksel Dice @0,5 | maskeli en iyi (**iyimser**) | bina P / R / F1 @0,5 | bina TP/FP/hasarli→enkaz @0,5 | bina F1 sahne disi (secilen sahne→esik) | bina F1 sahne disi (secilen sahne→esik) | bina F1 sahne disi (secilen sahne→esik) | bina en iyi F1 (**iyimser**) |
|---|---|---|---|---|---|---|---|---|
| post_best | 0,507 | 0,509 @ 0,45 | 0,493 / 0,412 / 0,449 | 33/34/7 | 0,389 (…8700→0,45) | 0,482 (…7E00→0,40) | 0,492 (…8E00→0,45) | 0,475 @ 0,45 (P 0,475 / R 0,475) |
| bright_post_seed1 | 0,403 | 0,458 @ 0,10 | 0,611 / 0,138 / 0,224 | 11/7/5 | 0,494 (…8700→0,10) | 0,442 (…7E00→0,30) | 0,467 (…8E00→0,10) | 0,500 @ 0,10 (P 0,488 / R 0,512) |
| bright_post_seed2 | 0,379 | 0,433 @ 0,10 | 0,538 / 0,175 / 0,264 | 14/12/1 | 0,367 (…8700→0,10) | 0,366 (…7E00→0,30) | 0,392 (…8E00→0,10) | 0,428 @ 0,15 (P 0,430 / R 0,425) |
| bright_post_seed3 | 0,409 | 0,449 @ 0,10 | 0,800 / 0,200 / 0,320 | 16/4/3 | 0,474 (…8700→0,15) | 0,442 (…7E00→0,30) | 0,257 (…8E00→0,45) | 0,478 @ 0,15 (P 0,569 / R 0,412) |
| d1_xbd_zero_shot | 0,396 | 0,563 @ 0,15 | 0,773 / 0,212 / 0,333 | 17/5/4 | 0,430 (…8700→0,20) | 0,449 (…7E00→0,15) | 0,267 (…8E00→0,45) | 0,478 @ 0,20 (P 0,423 / R 0,550) | 

### Ne söylüyor (1–3)

- **Eşik sorunu çözmüyor.** Bizim modellerin en iyi eşiği sahneden sahneye çok oynuyor; seed1'de 0,25 ile 0,90
  arasında. Eşik bir sahnede seçilip diğer sahnelerde ölçülünce seed1'in Dice'ı 0,13–0,15'te kalıyor. İyimser
  (aynı veride seçilmiş) en iyi değer bile 0,165. post_best'te en iyi eşik 0,95'e dayanıyor, yani model
  olasılıkları kalibre değil.
- **Eşik KATE'e taşınınca bozuluyor.** İslahiye'de seçilen eşik KATE val'de post_best'i 0,543'ten 0,167'ye
  düşürüyor. Yalnız seed1'de iki veri setinin eşiği uyuşuyor (0,80 / 0,75).
- **Yanlış alarmların %94–98'i bina dışında.** `outputs/yanlis_alarm.png`'deki en kötü 12 karonun 10'unda hiç
  enkaz yok. İşaretlenenler çoğunlukla ağaç kümeleri, özellikle karlı zemindeki koyu çam ağaçları.
- **Sahne etkisi var, bakış açısı açıklamıyor.** En eğik sahne (…8E00, 28°, 13 Şubat) bütün U-Net'lerde en az
  yanlış alarmı ve en yüksek Dice'ı veriyor. Yanlış alarmların çoğu 7 Şubat'ın iki sahnesinden geliyor (6° ve
  23°). Galerideki karlı karolar bu iki sahneden. Kar, tarih ve sahne birbirinden ayrılamıyor; neden tek başına
  kanıtlanmadı.
- **d1 (yalnız xBD, önce+sonra) belirgin şekilde daha iyi.** 0,5 eşiğinde Dice 0,382'ye karşı seed1 0,157.
  Sahne dışı Dice 0,25–0,47, yanlış alarm pikseli seed1'in yaklaşık 1/34'ü (31.771'e karşı 1.083.855).
  Recall benzer (%25 / %28). Fark neredeyse tamamen yanlış alarmda: değişim (önce/sonra) bilgisi ağaç ve kar
  gibi "hep orada olan" dokuyu eliyor.
- **Bina sınırıyla maskelenince fark kapanıyor.** Bu bir üst sınır ölçümü. Maskeli piksel Dice bütün
  modellerde 0,38–0,51'e çıkıyor (post_best 0,507, en yüksek). Bina düzeyinde sahne dışı F1 değerleri
  0,26–0,49 arasında ve modeller birbirine yakın. Yani bina içinde modellerimiz d1'den kötü değil; kayıp bina
  dışında.
- **Sayı az, gürültü büyük.** Kapsaması yeterli binalardan yalnız 80'i enkaz. Tohumlar arası fark (0,057–0,157)
  ve sahne dışı ölçümler gürültünün büyük olduğunu gösteriyor. 0,01–0,02'lik farklara anlam yüklenmemeli.

## 4) En çok yanlış alarm üreten 12 İslahiye karosu

`outputs/yanlis_alarm.png` dosyası seed1 modelinin 0,5 eşiğindeki tahminlerinden çizildi. Karolar yanlış alarm
piksel sayısına göre sıralı: 00000967, 912, 937, 892, 958, 947, 948, 919, 938, 964, 893, 929.

- 10 karoda enkaz yok; hepsi 7 Şubat sahnelerinden (7'si …7E00, 3'ü …8700). Çoğu karlı orman, ikisi tarla ve ağaç sırası.
- 919 ve 929 kent içi karolar. Bulunan enkaz (yeşil) ile kaçırılan enkaz (sarı) yan yana; sağlam binalarda
  (mor) da az sayıda yanlış alarm var.

## 5) d1_xbd_zero_shot

Sonuçlar yukarıdaki tablolarda son satırda.

- Ölçüm aynı, girdi farklı: d1 deprem öncesi BRIGHT optik karosunu da kullanıyor.
- KATE val'de çalıştırılmadı; istenmedi ve KATE'in önce görüntüsüyle ayrı bir hazırlık gerekirdi.
- Dış projenin kendi değerlendirmesi farklı: bina düzeyinde, Kahramanmaraş test yarısında. O sayılar burada
  kullanılmadı.

## 6) Envanter (model çalıştırılmadı)

**`data/xbd/train`:**
- 2799 önce/sonra çifti var, eşi eksik görüntü yok.
- Her çiftin önce/sonra JSON etiketi ve sonra hedef PNG'si var.
- Hedef piksel değerleri: 0 arka plan, 1 hasarsız, 2 az, 3 çok, 4 yıkılmış.
- 897 çiftte yıkılmış (4) piksel var.

| olay | çift | yıkılmış içeren çift |
|---|---|---|
| guatemala-volcano | 18 | 4 |
| hurricane-florence | 319 | 14 |
| hurricane-harvey | 319 | 75 |
| hurricane-matthew | 238 | 167 |
| hurricane-michael | 343 | 181 |
| mexico-earthquake | 121 | 2 |
| midwest-flooding | 279 | 34 |
| palu-tsunami | 113 | 78 |
| santa-rosa-wildfire | 226 | 160 |
| socal-fire | 823 | 182 |
| **toplam** | **2799** | **897** |

Depremden gelen yıkılmış örnek çok az: Mexico'da 2 çift.

**`data/xbd_patches`:**
- 159.794 üçlü var: `_pre.npy` ve `_post.npy` (64×64×3, float32), `_cva.npy` (64×64, float32).
- **Etiket dosyası yok.** Dosya adları UUID; bu klasörde xBD karolarına geri bağlantı yok.
- Faz 3'ün Siamese/CVA deneyinden kalma (git: `2d142d2`, `faz3-siamese` dalı). Etiketlerin nerede tutulduğu bu
  klasörden anlaşılmıyor.

**Kahramanmaraş BRIGHT önce görüntüsü ile `inputs/maxar_2022-07-26_10300100D797E100.tif` (yalnız künye):**
- BRIGHT önce karolarında (160 karo) künyede tarih, sahne ya da uydu bilgisi yok; tek etiket `AREA_OR_POINT=Area`.
- Piksel boyları farklı: BRIGHT 160 karonun hepsinde 0,3127 m, 2022-07-26 görüntüsünde 0,30518 m. İkisi de
  EPSG:32637.
- 16 Kahramanmaraş karosu 2022-07-26 görüntüsünün sınırlarıyla kesişiyor.
- **Sonuç:** ızgaralar farklı, yani en azından farklı bir işlenmiş ürün. Çekim tarihi ve sahnenin aynı olup
  olmadığı künyeden **belirlenemedi**. Negatif kontrolde 2022-07-26'yı BRIGHT önce görüntüsünden bağımsız
  saymak için bu belirsizlik yazılmalı.

## Sıradaki eğitim için öneri

**Öneri:** girdiye deprem öncesi görüntüyü ekleyen bir değişim modeli (önce+sonra, 6 kanal ya da Siamese).

Eğitim verisi:
- xBD'nin 2799 etiketli çifti.
- BRIGHT eğitim şehirleri (Antakya, Osmaniye, Gaziantep), önce + Maxar sonra.
- KATE (önce görüntüsü de var).

Seçim: İslahiye, eşik sahne dışında seçilerek.

**Gerekçe:**
1. **Kanıt güçlü.** Türkiye'yi hiç görmemiş xBD-yalnız d1, İslahiye'de bizim en iyi modelimizin Dice'ını 2,4 kat
   geçiyor (0,382'ye karşı 0,157). Yanlış alarmı 34 kat az. Fark eşikle ya da tohumla kapanacak büyüklükte değil.
2. **Asıl sorun yalnız sonraya bakan girdide.** Yanlış alarmların %94–98'i bina dışında ve ağaç/kar dokusunda.
   Bu doku depremden önce de orada; önce görüntüsü bunu ayırt etmenin en doğrudan yolu.
3. **Bina içinde zaten benzeriz.** Maskeli ölçümde bütün modeller yakın. Daha fazla tohum ya da kayıp ayarı
   bina dışı sorunu çözmez.
4. **Veri hazır.** xBD çiftleri etiketleriyle diskte. BRIGHT önce karoları da diskte, eğitim şehirlerinin hepsi
   için.

**Ön koşullar ve riskler (karar sizde):**
- **Mimari değişikliği.** Sistemde şu an tek görüntülü model var. Önce görüntüsü kullanmak çalışma anında da
  önce görüntüsü gerektirir; Kahramanmaraş sahası için `inputs/` içinde 2022-07-26 var. Bu bir mimari
  değişikliği, KARARLAR.md'ye yeni karar gerekir. Varsayılan model yine ayrı bir karar.
- **Hizalama.** Önce/sonra hizalaması değişim modelinde daha da önemli. 6a'daki hizalama (Kahramanmaraş'ta
  %69'u komşu kayması) test sırasında hata kaynağı olabilir.
- **Lisans.** d1'i başlangıç ağırlığı olarak kullanmak işi hızlandırır ama dış projenin lisansı
  (CC BY-NC-SA 4.0, aynı lisansla paylaşım) bizim modele de geçer. Sıfırdan eğitmek bu bağı kurmaz.
- **Ölçüm gürültüsü.** İslahiye'de 80 enkaz binası var; seçim gürültülü. En az 3 tohum ve sahne dışı eşik
  şart.

**İkinci seçenek (tek görüntülü modelde kalırsak):**
- Eğitim şehirlerinden ağaç/kar içeren zor negatif kırpımlar eklemek.
- Çalışma anında tahmini OSM bina sınırlarıyla maskelemek.

Maskeli üst sınır (0,38–0,51) bunun tavanını gösteriyor. OSM sınırları BRIGHT kadar iyi olmayacağı için gerçek
değer daha düşük çıkar.
