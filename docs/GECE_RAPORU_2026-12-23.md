# Gece raporu, 2026-12-23

Dal: `kesif-gece` (`origin/v4` `296bdb1` üzerinden). Görev kartı: `GOREV_GECE_KESIF.md`.

## Durum listesi

| Bölüm | Durum | Sonuç |
|---|---|---|
| 0. Hazırlık ve izin provası | bitti | Bütün izinler çalıştı; yalnız Zenodo komutla okumayı reddediyor (HTTP 403). |
| 1. Eğitim verisi sızıntı kontrolü | bitti | **Sızıntı var:** KATE-CD'nin 486 karosundan **135'i Kahramanmaraş'ta** (113'ü eğitim bölümünde); 19'u 1 km'lik test sahasının üstünde ve sahanın %83'ünü kaplıyor. |
| 2. Toplu rota ölçümü | bitti | 54.000 rota ölçüldü: EMSR R=25 ile çiftlerin %86,8–97,9'unda açık rota kaldı, ortalama uzama 108–370 m. |
| 3. İkinci kontrol sahası | bitti | Enkazsız ikinci görüntü için **Adıyaman 2023-01-18** uygun; Nurdağı ve Türkoğlu yalnız enkazlı taraf için uygun; Malatya uygun değil. |
| 4. Veri seti taraması | bitti | 25 aday: 1 işe yarar (**HOTOSM Türkiye**, 3239 yıkık bina, koordinatlı), 4 belki, gerisi elendi. |
| 5. Web sayfası üç bölgede | bitti | Üç bölge, iki tarih hatasız; hesap internetsiz de çalışıyor, ama harita altlığı ve Leaflet internet istiyor. |
| 6. Bitmiş adımların denetimi | bitti | Adım 2, 4, 5 "bitti" şartını sağlıyor, **7 ve 8 kısmen**; 66 bozma denemesinin 42'sini testler yakalamadı. |

Boş disk: başta 17 GB, sonda 15 GB (`df -h ~`). Karar taslakları en sonda.

## Bölüm 0: Hazırlık

- Uyku engeli: `systemd-inhibit --list` çıktısında `gece-isi`, `sleep:idle`, `block` (PID 90352, 10 saat).
- Ayrı ortam `~/veri_kesif/ortam`: opencv 5.1.0, datasets 5.2.0. `disaster` ortamına paket eklenmedi.
- Hugging Face HTTP 200, GitHub HTTP 200, Maxar HTTP 206, Zenodo **HTTP 403** (`curl`). Zenodo'nun engeli aşılmaya çalışılmadı.
- `post_best.pth` indirildi, SHA256 `SHA256SUMS.txt` ile aynı (`b563b904…`).

## Bölüm 1: Eğitim verisi test sahasına sızmış mı?

**Evet, ve yalnız test sahası değil.** Kahramanmaraş kutusunun tamamında (36.85–37.00 / 37.50–37.65) KATE-CD'nin **135 karosu** bulundu: 113 eğitim, 8 doğrulama, 14 test. Yani KATE-CD eğitim bölümünün %28'i (113/404) Kahramanmaraş. Liste: `docs/sizinti_kate_maras_kutu.csv` (`python -m scripts.sizinti_yogun kutu_liste`).

Test sahasında: KATE-CD'nin 486 karosundan 19'u Kahramanmaraş test sahasının (37.5800 / 36.9300, 1000 m) üstüne düşüyor ve sahanın %83'ünü kaplıyor. 17'si eğitim, 1'i doğrulama, 1'i test bölümünde. Liste: `docs/sizinti_kate.csv`.

| Saha | Eşleşen karo | train / validation / test | Sahanın kaplanan kısmı |
|---|---|---|---|
| maras (test sahası) | 19 | 17 / 1 / 1 | %83 |
| malatya | 12 | 11 / 1 / 0 | %52 |
| adiyaman | 0 | – | – |
| nurdagi (AOI16) | 0 (daha az kesin) | – | – |
| turkoglu (AOI17) | 0 (daha az kesin) | – | – |

Komut: `python -m scripts.sizinti_yogun liste`.

**Neyi etkiliyor**
- `scripts/train.py`, KATE-CD'nin `train` bölümüyle eğitiyor. `post_best.pth` de bu düzenle eğitildiyse test sahasının deprem sonrası görüntüsünü etiketiyle birlikte görmüştür. Hangi komutla eğitildiği bu gece doğrulanmadı.
- `adim6-bright` dalındaki `scripts/train_bright.py` (`78ddf85`), KATE-CD `train` bölümünü eğitime katıyor (sonra 0,25, önce 0,20/3 ağırlık). K-10'daki "Kahramanmaraş'ın tamamı eğitimin dışında" şartı bu haliyle sağlanmıyor.
- K-10'a uymak için kutu listesindeki 135 karo üç bölümden de çıkarılmalı: model seçiminde kullanılan doğrulama bölümünün 8, test bölümünün 14 karosu da Kahramanmaraş.
- KATE-CD'nin kendi test sonucu (T6, Dice 0,51) da şehir ayrımı yapmıyor: aynı şehrin karoları hem eğitimde hem testte.
- EBD veri setinde aynı kontrol yapılmadı.

**Yöntem ve sınaması**

KATE-CD'de konum bilgisi yok (dosya adı, EXIF ve XMP'ye bakıldı). İki bağımsız yöntem kullanıldı:

1. *SIFT + RANSAC* (`scripts/sizinti_kontrol.py`, sınama: `sina`). Eşik 8 uyumlu nokta.
   - (a) Aynı görüntüden bozulmuş parça: 80/80 bulundu, hepsi doğru yerde.
   - (b) Başka tarih: zayıf. Yalnız 8 ve 11 Şubat arasında 19/20; öbür tarih çiftlerinde 0–3/20 (bu sınamada eşik 15'ti).
   - (c) Başka şehir: 0/80 yanlış eşleşme. Ayrıca 740 negatifte en yüksek değer 3.
2. *Yoğun gradyan eşleme* (`scripts/sizinti_yogun.py`, sınama: `sina`). (b) zayıf çıktığı için eklendi. Sahte karolar kesildikleri çekimin dışındaki tarihlerde arandı: 120/120 doğru yer. Negatiflerde arama başına puan en çok 6,6; karar eşiği 10.

İki yöntem maras ve malatya için **aynı** karoları buldu (19 ve 12). Üçüncü kanıt: bulunan 31 karonun hepsi UTM 37N'de aynı 256 m ızgarasına oturuyor (sapma en çok 8 m). En güçlü eşleşmeler yan yana çizilip gözle doğrulandı: `outputs/sizinti_maras.png`, `outputs/sizinti_malatya.png`.

KATE-CD karoları 0,5 m piksel ve 256 m kenar çıktı (`outputs/sizinti_sift.csv`, `karo_piksel_m`).

**Kutunun tamamı** (`python -m scripts.sizinti_yogun kutu`, PID 94749, yaklaşık 25 dk): 8, 11 (iki çekim) ve 28 Şubat görüntüleri tarandı; kutunun %57–89'unu kaplıyorlar.
- 139 karonun en iyi yeri 256 m ızgarasına oturdu. Şansla yaklaşık 3 beklenir.
- Puanı 90'ın altındaki 56 karo tek tek gözle kontrol edildi (`outputs/sizinti_maras_kutu.png`): 52'si aynı yer, **4'ü yanlış** (`train_390`, `train_113`, `train_57`, `train_292`) ve listeden çıkarıldı. Puanı 90 ve üstü olanların hepsine bakılmadı; ızgaraya oturmayan yerlerin en yüksek puanı 65.
- Test sahasında bulunan 19 karonun hepsi bu taramada da çıktı.
- Görüntü olmayan yerlerdeki karolar bulunamaz, yani 135 alt sınırdır.

**Sınırlar:** "0" yalnız bakılan 1 km'lik kare için geçerli, şehrin tamamı için değil. Nurdağı ve Türkoğlu'nda tek tarih olduğu için duyarlılık daha düşük: iki aramalı sınamada adıyaman karolarının 34/40'ı, malatya karolarının 26/40'ı eşiği geçti. Eşik altında kalıp ızgaraya oturan aday sayısı üç sahada da şans beklentisiyle aynı (3–5, beklenen 4,3).

**T6 model testi**
- Yeni ortamda (`~/veri_kesif/ortam`): `62 passed`. T6: `ayri: 0.5129 | mozaik: 0.5098 | fark: 0.0031`, Kuzey'in sonucuyla aynı.
- `disaster` ortamında: `1 failed, 61 passed`. Neden: `ModuleNotFoundError: No module named 'datasets'` (`dr/data.py:5`). `environment.yml`'de `datasets` var ama bu laptopun ortamında kurulu değil. Dosyalar yokken T6 atlanıyordu, şimdi dosyalar var ve paket eksikliği görünüyor. Kart gereği `disaster` ortamına paket eklenmedi.

## Bölüm 2: Toplu rota ölçümü

Komut: `LC_ALL=C python -m scripts.toplu_olcum --aoi <AOI> --tarih <bugun|2023-02-05>`. Tablolar: `docs/OLCUM_TABLOLARI.md`.
Grafikler `outputs/toplu_*.png` (git'te yok).

- Ön kontrol (`--dene`): A→B hasarsız 4270 m, EMSR R=25 4522 m. İkisi de bilinen değer.
- 3 bölge × 2 harita × 9 durum × 1000 çift = 54.000 satır. Altı dosyanın hepsinde 1000 çift ve çift başına 9 satır var. Hiçbir çiftte EMSR'li rota hasarsızdan kısa çıkmadı.
- Bütün haritalar indi, ikinci denemeye gerek kalmadı.

Öne çıkanlar (`docs/OLCUM_TABLOLARI.md`):

| Ölçü | AOI17 bugün / 2023 | AOI16 bugün / 2023 | AOI04 bugün / 2023 |
|---|---|---|---|
| Açık rota, EMSR R=25 | %97,9 / %86,8 | %95,9 / %95,9 | %96,7 / %96,7 |
| Açık rota, + fay | %97,9 / %86,8 | %93,2 / %81,8 | %96,7 / %96,7 |
| Ort. uzama, EMSR R=25 | 112 m / 116 m | 108 m / 144 m | 313 m / 370 m |
| Belirsiz yol, + fay + sıvılaşma | 75 m / 156 m | 166 m / 155 m | 90 m / 99 m |
| Belirsiz yol, en güvenli κ=3 | 29 m / 79 m | 41 m / 37 m | 18 m / 23 m |

- **Hangi haritanın kullanıldığı sonucu değiştiriyor.** AOI17'de açık rota oranı deprem günü haritasında 11 puan daha düşük.
- Fay katmanı yalnız AOI16'da etkili. AOI17 ve AOI04'te hiçbir yeni kenar kapatmıyor.
- Sıvılaşma katmanı yalnız AOI17'de anlamlı. AOI04'te etkisi sıfır, çünkü oradaki en büyük değer 0,093, 0,10 eşiğinin altında (raster kutu okuması). AOI16'da yalnız güney sınırındaki 4 kenar eşiği geçiyor (0,115; `sivilasma_degerleri`).
- κ büyüdükçe belirsiz yol azalıyor, rota uzuyor. κ=3'ten κ=10'a geçmenin kazancı küçük.

Dikkat: Uzama ve risk yalnız açık rotası olan çiftlerin ortalamasıdır. AOI16'nın 2023 haritasında fay eklenince ortalama uzunluğun düşmesi (2117 → 1810 m) bundandır: fay yüzünden açık rotası kalmayan 141 çiftin hasarsız ortalaması 3742 m, kalanlarınki 1669 m. "Belirsiz" işareti her durumda R=25 ile konuldu.

## Bölüm 3: İkinci kontrol sahası

Kareler: `python -m scripts.kontrol_sahasi` → `inputs/kontrol/`. Hepsi 1000 m, 3277×3277 piksel, 0,305 m'ye örneklenmiş. "Gerçek piksel" ve "bakış açısı" Maxar kataloğundan (`gsd`, `off_nadir`). Bu görüntülerde **hiçbir model çalıştırılmadı.**

| Saha | Tarih | Gerçek piksel (m) | Boş piksel | Bakış açısı | Gözle |
|---|---|---|---|---|---|
| maras | 2022-07-26 | 0,54 | %0 | 23,2° | temiz, yaz |
| maras | 2023-02-08 | 0,77 | %0,35 | 39,8° | güneybatıda duman, uzun gölge |
| maras | 2023-02-11 | 0,61 | %0 | 30,5° | hafif pus |
| maras | 2023-02-28 | 0,65 | %0 | 33,3° | soluk, hafif pus |
| adiyaman | 2023-01-18 | 0,47 | %0,03 | 6,1° | bulut ve kar yok, uzun kış gölgesi, birkaç parlak yansıma çizgisi |
| adiyaman | 2023-02-08 | 0,87 | %0,53 | 43,0° | bulut yok, çok eğik, bulanık |
| malatya | 2021-08-18 | 0,36 | %0,01 | 23,1° | temiz, yaz |
| malatya | 2023-02-10 | 0,92 | %0 | 44,8° | **karla kaplı**, çok eğik |
| nurdagi | 2023-02-11 | 0,61 | %0,06 | 30,5° | temiz |
| turkoglu | 2023-02-11 | 0,61 | %0,12 | 30,5° | temiz, çoğu tarla ve sanayi |

**Uzman haritası (EMSR648) görüntüye oturuyor mu?** Evet, blok düzeyinde. `outputs/kontrol_emsr.png` ve büyütülmüş hali açılıp bakıldı: blok kenarları sokakları izliyor, belirgin kayma görülmedi (ölçülmedi, yalnız göz). Karedeki blok sayıları (`builtUpA`):

| Saha | Destroyed | Damaged | Possibly damaged | No visible damage |
|---|---|---|---|---|
| nurdagi (AOI16) | 3 | 13 | 3 | 94 |
| turkoglu (AOI17) | 4 | 7 | 6 | 6 |

Harita blok düzeyinde: bir blok "Destroyed" diye içindeki her bina yıkık değil. Nurdağı'nda işaretlenmemiş bloklarda da enkaza benzeyen yerler görünüyor. Bu yüzden bina bina doğruluk ölçmeye uygun değil.

**Eğitim verisiyle çakışma**

| Saha | KATE-CD (Bölüm 1) | BRIGHT (`quake-damage-tr/results/split/tiles.csv`, 1113 karo) |
|---|---|---|
| maras | 19 karo | 16 karo, sahanın %100'ü |
| adiyaman | bulunmadı | 25 karo, sahanın %100'ü |
| malatya | 12 karo | 16 karo, sahanın %100'ü |
| nurdagi | bulunmadı (daha az kesin) | 0 |
| turkoglu | bulunmadı (daha az kesin) | 0 |

EBD ile çakışma bakılmadı.

**Karar önerisi**

| Saha | Kullanılabilir mi | Neden |
|---|---|---|
| adiyaman 2023-01-18 | **Evet, ikinci enkazsız görüntü** | Depremden 19 gün önce, deprem sonrasıyla aynı mevsim. Şart: K-10'daki gibi Adıyaman eğitime girmeyecek. |
| nurdagi, turkoglu 2023-02-11 | Yalnız enkazlı taraf için | Açık katalogda bu iki nokta için deprem öncesi görüntü yok (7–8, 11 ve 28 Şubat var). |
| malatya | **Hayır** | Deprem sonrası tek görüntü karlı ve 45° eğik; ayrıca KATE-CD eğitiminde 11 karo var. |
| maras | Ana test sahası, ama önce 135 KATE karosu eğitimden çıkmalı | Bölüm 1 |

HEDEFLER Adım 6'nın istediği iki enkazsız görüntü: maras 2022-07-26 ve adiyaman 2023-01-18. Dikkat: Adıyaman'ın deprem sonrası görüntüsü (43°, 0,87 m) öncesine göre (6°, 0,47 m) çok daha kötü; ikisi arasındaki tespit farkı yalnız enkazdan gelmez.

## Bölüm 4: Veri seti taraması

Aranan yerler: Hugging Face, GitHub, Kaggle, Mendeley, HDX (`data.humdata.org`) arama arayüzleri ve web araması. Zenodo komutla 403 verdiği için yalnız web aramasından bakıldı. 25 aday sınırında duruldu. Bu bölüm set set değil, tek commit ile gönderildi (karttan sapma).

### İşe yarar

**HOTOSM Turkey Destroyed Buildings** ([HDX](https://data.humdata.org/dataset/hotosm_tur_destroyed_buildings), 0,2 MB, ODbL)
- 3239 yıkık bina poligonu, **koordinatlı**, bina düzeyinde. Kaynak alanı: çoğu `cscrs` (1542) ve `CopernicusEMS` (739). Görüntü içermez; Maxar açık görüntüsüyle (CC BY-NC 4.0, 0,3–0,9 m) eşlenir.
- Şehirler (kaba kutularla sayım): Antakya 743, Nurdağı 540, Adıyaman 514, Kırıkhan 416, İslahiye 266, Kahramanmaraş 236, Elbistan 102.
- Beş örnek (`python -m scripts.veri_ciz` → `outputs/veri_hotosm_tur.png`) ve Nurdağı karesi (`outputs/veri_hotosm_nurdagi.png`, 171 poligon) açılıp bakıldı: poligonların çoğu enkazın üstünde. Eksikler de var: eğik görüntülerde birkaç metre kayma, etiketi olmayan enkaz, sağlam görünen ama işaretli birkaç bina.
- **Neden önemli:** EMSR648 Nurdağı'nda blok düzeyinde; bu set bina düzeyinde ikinci bir kaynak. Kahramanmaraş poligonları eğitime girmemeli.

### Belki

| Set | Lisans | Neden "belki" |
|---|---|---|
| [HOTOSM Myanmar Damaged Buildings](https://data.humdata.org/dataset/hotosm_mmr_damaged_buildings) (2,9 MB, 2765 kayıt) | ODbL | Bina düzeyinde ve koordinatlı; 2241'i Maxar 2025-03-31 çekiminin (0,49 m) içinde. Ama etiket yalnız "damage=yes", yıkık ve hasarlı ayrılmamış. Çizim: `outputs/veri_hotosm_mmr.png`. |
| [MEDBFS](https://github.com/ziwen-hash/MEDBFS) (veri Zenodo 11241134'te) | CC BY-NC | "Tamamen yıkık" sınıfı var, 0,3–0,75 m, 5 deprem. İndirilemedi (Zenodo 403), örneğe bakılmadı. **Türkiye bölümü Kahramanmaraş'ı içeriyor**; kullanılırsa yalnız öbür ülkeler. |
| xBD, laptoptaki `~/disaster-routing/data/xbd` | CC BY-NC-SA 4.0 | Yalnız `palu-tsunami` işe yarar: 4966 yıkık bina, 113 karonun 78'inde (~0,7 m), ama deprem + tsunami. `mexico-earthquake`: 121 karoda yalnız **2** yıkık bina. Çizim: `outputs/veri_xbd_palu.png`. |
| [Blackshark değişim poligonları](https://github.com/uxduck/Turkey-Earthquake-2023-Building-Change-Detection) (605 poligon) | CC BY-NC | Koordinatlı, Nurdağı ve İslahiye ağırlıklı. Ama model çıktısı ve 2018–2021 görüntüsüyle karşılaştırma; depremle ilgisiz değişim de var (sahipleri söylüyor). Çizimde sağlam binalar da işaretli: `outputs/veri_blackshark.png`. |

### İşe yaramaz ya da yalnız not

| Set | Neden |
|---|---|
| [TE23D](https://ieeexplore.ieee.org/document/10824929) (1183 görüntü, 2080 poligon) | İndirme bağlantısı, piksel boyu ve lisans bulunamadı. |
| [QuickQuakeBuildings](https://github.com/ya0-sun/posteq-saropt-buildingdamage) | Veri TeraBox'ta. İslahiye, etiketi zaten HOTOSM'dan; HOTOSM'u doğrudan kullanmak daha iyi. |
| [TUE-CD](https://github.com/RSMagneto/MSI-Net) (1656 parça, 2338 yıkık) | Verinin lisansı yazmıyor; Kahramanmaraş içeriyor ve koordinat belirtilmemiş: sızıntı riski. |
| [ST_Turkey_2023](https://github.com/ai4city-hkust/SmartTransfer) | Lisans yok; makalesine göre KATE-CD'den türetilmiş: aynı sızıntı riski. |
| Microsoft [Mandalay](https://data.humdata.org/dataset/myanmar-earthquake-building-damage-assessment-from-3-28-2025), [Naypyidaw](https://data.humdata.org/dataset/myanmar-earthquake-naypyidaw-building-damage-assessment-from-03-31-2025), [Caraballeda](https://data.humdata.org/dataset/venezuela-earthquakes-building-damage-assessment-in-caraballeda) | Etiket model tahmini, insan etiketi değil (Myanmar için sayfada yazıyor). |
| [HOTOSM Venezuela](https://data.humdata.org/dataset/venezuela-m-7-5-earthquake-building-damage-assessment) | Lisans "Other"; birim bina değil, ızgara alanı. |
| [Mendeley 8myf3nj6ng](https://data.mendeley.com/datasets/8myf3nj6ng/1) (2,6 GB tek dosya) | Açıklamasına göre yalnız bina maskesi, yıkık etiketi yok. |
| [UAVs-TEBDE](https://data.mendeley.com/datasets/5m349hfvkb/2) | Drone ve haber görüntüsü (K-2). |
| Kaggle [buraktaci](https://www.kaggle.com/datasets/buraktaci/turkiye-earthquake-2023) | Ekran görüntüsü, tek tek bina resimleri, "değiştirme yasak" lisansı. |
| Kaggle [samin156 Haiti](https://www.kaggle.com/datasets/samin156/haitiearthquakedataset), [turkertuncer](https://www.kaggle.com/datasets/turkertuncer/turkiye-earthquake-2023-damaged-buildings) | Lisans "Unknown". |
| HF [Argoubi INGV](https://huggingface.co/datasets/Argoubi/building-damage-assessment-ingv) | Lisans ve görüntü türü yazmıyor. |
| HF [Puerto Rico](https://huggingface.co/datasets/KwasiKodie/Puerto-Rico-Building-Damage-Segmentation) | Kasırga, deprem değil. |
| HF [DisasterM3](https://huggingface.co/datasets/Kingdrone-Junjue/DisasterM3) | Erişim onayı istiyor. |
| [Sulawesi 2018 Copernicus](https://data.humdata.org/dataset/ma-sulawesi-earthquake-2018-copernicus-building-damage-classfcn) | Yalnız nokta, bina şekli yok. |
| [emrtunali/enkaz](https://github.com/emrtunali/enkaz) | Yeni etiket yok (BRIGHT + Maxar), lisans yok. Yöntemi K-10'a çok benziyor, okumaya değer. |
| [JaneKravchenko](https://github.com/JaneKravchenko/EarthquakeDamageDetection) | Lisans ve veri açıklaması yok. |
| [EOS-RS Türkiye](https://data.humdata.org/dataset/eos-rs-turkiye-syria-earthquake-feb-2023) | Hasar haritası ürünü, bina etiketi değil. |

Zaten kullanılan BRIGHT, EBD ve KATE-CD aday sayılmadı.

## Bölüm 5: Web sayfası üç bölgede

Sunucu 5001 portunda (`python -m web.app --port 5001`); süreler tek ölçüm. Katman sayıları `/api/senaryo` cevabından.

| Bölge | Tarih | Senaryo ilk / ikinci (sn) | Kapalı / belirsiz / gecikmeli / fay | A–B rota (sn) | En kısa / en güvenli |
|---|---|---|---|---|---|
| AOI17 | bugün | 0,77 / 0,02 | 14 / 77 / 282 / – | 0,08 | 4522 / 4522 m |
| AOI17 | 2023-02-05 | 0,47 / 0,01 | 6 / 70 / 162 / – | 0,03 | **açık rota yok**, temizleme rotası dönüyor |
| AOI16 | bugün | 0,97 / 0,02 | 32 / 103 / 160 / 24 | 0,04 | 6400 / 7246 m |
| AOI16 | 2023-02-05 | 0,56 / 0,01 | 20 / 49 / 127 / 11 | 0,03 | 4812 / 5752 m |
| AOI04 | bugün | **10,0** / 0,10 | 280 / 772 / 10 / – | 0,53 | 13287 / 13287 m |
| AOI04 | 2023-02-05 | **9,7** / 0,11 | 300 / 849 / 13 / – | 0,47 | 13476 / 13893 m |

Hata yok, bütün cevaplar 200.

**İnternetsiz sunum:** İkinci bir sunucu (5002) ulaşılamayan vekil adresle açıldı (aynı vekille `curl` internete çıkamadı). Altı senaryo ve rota aynı sonucu verdi, `cache/` dosyaları değişmedi. Yani hesap internetsiz çalışıyor. **Ama sayfa çalışmaz:** `web/static/index.html` Leaflet'i `unpkg.com`'dan, harita altlığını `tile.openstreetmap.org`'dan alıyor (satır 7, 8, 65). Tarayıcıda internetsiz denenmedi.

**Sunum için iki not**
- AOI04 ilk açılışta 10 saniye bekletiyor; sunumdan önce bir kez açılmalı.
- AOI17 + 2023-02-05'te "Örnek A–B" açık rota bulmuyor (4522 m örneği yalnız "bugün" haritasında).

**Hatalı girdiler**

| Girdi | Cevap |
|---|---|
| Bölge dışı nokta | 400, "Nokta bolgenin disinda: 37.00000, 35.00000" |
| Yanlış tarih / bölge | 400, "Bilinmeyen bolge veya tarih" |
| Eksik ya da bozuk nokta | 400, "'a' parametresi 'enlem,boylam' olmali" |
| kappa = -1 | 400, "kappa 0-100 arasinda olmali" |
| kappa = "abc" | 400, ama mesaj İngilizce: "could not convert string to float: 'abc'" (küçük eksik) |
| Açık rota yok (60 rastgele çiftin 4'ü) | 200, `en_kisa: null` + en az temizleme gerektiren rota (örnek: 1 kapalı parça, 1733 m) |

İki sunucu da kapatıldı.

## Bölüm 6: Bitmiş adımların bağımsız denetimi

Her adım için ayrı bir alt ajan, sırayla, `~/veri_kesif/kopya` klonunda (`296bdb1`) çalıştı. Hiçbir şey düzeltilmedi. "Doğruladım" yazan satırları raporu yazan oturum ayrıca kendisi kontrol etti; öbürleri ajanın bulgusudur.

| Adım | "Bitti" şartı | Bozma: kırılan / kırılmayan | En önemli eksik |
|---|---|---|---|
| 2 | sağlanıyor | 5 / 5 | Yol uzunluğu iki kez sayılıyor (77 değil yaklaşık 39 km) |
| 4 | sağlanıyor | 5 / 6 | 20 m fay kuralının testi yok |
| 5 | sağlanıyor | 5 / 11 | Gecikme formülünü koruyan test yok |
| 7 | **kısmen** | 5 / 9 | `run_belirsiz` AOI16, AOI04 ve 2023 haritasında çöküyor |
| 8 | **kısmen** | 4 / 11 | Çift tıkla açılmıyor; rota uzak kavşaktan başlayabiliyor |

Toplam 66 bozma denemesinin 42'sini testler fark etmedi. Bu, kodun yanlış olduğunu göstermez; ileride bozulursa testlerin haber vermeyeceğini gösterir. Denemeleri ajanlar seçti, yani oran bütün kodu temsil etmez.

### Adım 2: Deprem günündeki yol haritası

**"Bitti" şartı sağlanıyor.** `load_graph` `tarih` alıyor, `python -m scripts.graf_karsilastir AOI17` farkı veriyor (365 düğüm, 1089 kenar). Belgedeki graf ve rota sayıları tuttu.

Bozma: 10 denemeden 5'i testleri kırdı, 5'i kırmadı.

Eksikler:
1. **"Toplam yol" çift yönlü yolları iki kez sayıyor** (`scripts/graf_karsilastir.py:28`). Bugün 200,06 km yerine tek sayımla 105,57 km; 2023 için 122,63 yerine 66,44 km. Yani fark 77 km değil, yaklaşık 39 km. *Doğruladım.* Tezde "77 km yol eklendi" yazılmamalı.
2. **Sunucunun tarihi uyguladığı denetlenmiyor** (`dr/overpass.py:47-53`). Tarih ayarını yok sayan bir sunucu bugünkü haritayı döndürürse, uyarısız "2023" diye kaydedilir. Şu anki üç bölgede böyle bir şey olmamış (yol kimliklerine bakıldı). *Koddan doğruladım.*
3. Karşılaştırma betiğinin ve `run_emsr --tarih` ayarının testi yok: ikisi de bozulunca testler geçiyor.
4. Belgedeki 228 / 384 / 445 / 583 yol sayısı tablosunu üreten betik ya da kayıt yok; yeniden üretilemedi.
5. Boş sunucu cevabı geçerli sayılıp kalıcı saklanıyor (`dr/overpass.py:47-53, 95-98`).

### Adım 4: Fay hattı katmanı

**"Bitti" şartı sağlanıyor.** `test_sehri_bolen_fay_rotayi_keser` fayın kestiği yolların kapandığını gösteriyor. `python -m scripts.run_fay AOI17 AOI16` çıktısı belgeyle aynı.

Bozma: 11 denemeden 5'i testleri kırdı, 6'sı kırmadı.

Eksikler:
1. **20 m kuralının testi yok** (`dr/katmanlar.py:26,32`, `dr/senaryo.py:21`). R, 20 yerine 2000 yapılınca bütün testler geçiyor. Testlerde fay ya yolu kesiyor ya 900 m uzakta. *Testleri okuyarak doğruladım.*
2. **"1276 → 3840 m (×3)" yalnız bugünkü haritada.** Deprem günü haritasında (`run_fay AOI16 --tarih 2023-02-05`) R=20'de iki yaka rotası 1420 m kalıyor, değişmiyor. *Çıktı dosyasından doğruladım.* Betik iki haritada farklı kavşak seçtiği için bu, aynı yolculuk değil. ×3 bir örnek olarak doğru, fayın genel etkisi diye sunulamaz.
3. 3840 m'lik rota, haritalanmış iki kırık parçası arasındaki 558 m'lik boşluktan geçiyor. Kırık orada sürüyorsa yol aslında kapalı olabilir; doğrulanmadı.
4. `test_yarim_fay_rotayi_uzatir` uzamayı göstermiyor: `L >= L0` şartı uzama olmadan da geçiyor. *Koddan doğruladım.*
5. "48 kenar" yönlü sayım; gerçek yol sayısı 23. Sunumda "48 yol" denmemeli.

### Adım 5: Sıvılaşma katmanı

**"Bitti" şartı sağlanıyor.** Eşik 0,10 ve gecikme 1,0 × uzunluk K-7'de gerekçesiyle yazılı, etkilenen yol sayısı raporlanıyor (433 kenar). Belgedeki eşik, rota ve 100 çift tabloları tuttu (`python -m scripts.run_sivilasma AOI17`); yalnız "AOI16 ortalama 0,008" üretilemedi (0,006 bulundu).

Bozma: 16 denemeden 5'i testleri kırdı, 11'i kırmadı.

Eksikler:
1. **Gecikme formülü korunmuyor** (`dr/katmanlar.py:99`). Formül sabit 100 m yapılınca testler geçiyor, çünkü sahte şehrin bütün kenarları zaten 100 m. *Koddan doğruladım.*
2. **Web'in kullandığı eşik ve çarpan korunmuyor** (`dr/senaryo.py:21`). Çarpan 0 yapılınca katman etkisiz kalıyor, testler geçiyor. *Koddan doğruladım.*
3. **Eşik gerekçesi zayıf.** K-22 0,10'u "olasılık" diye savunuyor, Adım 5 belgesi değerin olasılık değil alan oranı olduğunu söylüyor. 0,10'un neden 0,20'den iyi olduğu gösterilmemiş.
4. "45,5 km yol etkilendi" çift yönlü yolları iki kez sayıyor; tek sayımla yaklaşık 25 km.
5. `--carpan` değeri CSV'ye yazılmıyor, dosya aynı adla eziliyor (`scripts/run_sivilasma.py:84`).

### Adım 7: "Emin değilim" bilgisi

**"Bitti" şartı kısmen sağlanıyor.** İki rota üretiliyor, testi var ve güvenli rota gerçekten belirsiz yoldan kaçıyor (AOI16: 6400 m / 309 m belirsiz → 7246 m / 0 m). Ama A→B için uzunluk farkını yalnız web sayfası hesaplıyor; komut satırı yazmıyor ve farkın testi yok. Belgedeki AOI17 sayıları tuttu. Kalibrasyon sayıları kontrol edilmedi (model çalıştırmak yasaktı).

Bozma: 14 denemeden 5'i testleri kırdı, 9'u kırmadı.

Eksikler:
1. **`python -m scripts.run_belirsiz` yalnız AOI17 + bugünkü haritada çalışıyor.** `AOI16`, `AOI04` ve `AOI17 --tarih 2023-02-05` hepsi `NetworkXNoPath` ile çöküyor (`scripts/run_belirsiz.py:54`): rastgele çiftte yol yoksa yakalanmıyor. *Üçünü de çalıştırıp doğruladım.*
2. **Modelin düşük olasılıkları hiçbir programa bağlı değil.** `belirsiz_poligonlar` yalnız testte çağrılıyor; HEDEFLER "düşük olasılıklı bölgeler için" diyor. Çalışan tek kaynak EMSR'nin "Possibly damaged" blokları. *Kodda aradım, doğru.*
3. **"En kısa" rota aslında en ucuz rota** (uzunluk + gecikme). Bu yüzden güvenli rota daha kısa çıkabiliyor: AOI17'de bir çiftte en kısa 4200 m, güvenli 3704 m. *Çalıştırıp doğruladım.* Web metni o durumda "Güvenli rota -496 m daha uzun" der (`web/static/index.html:137`, koddan okundu). Ajanın ölçümü: AOI17'de 1000 çiftin 4'ü, AOI16'da 25'i.
4. İki nokta arasında paralel yol varsa rapor ve çizim yanlış yolu gösterebilir (`dr/belirsiz.py:82`). Bugünkü üç haritada böyle bir durum yok.

### Adım 8: Harita arayüzü

**"Bitti" şartı kısmen sağlanıyor.** Sayfa açıldıktan sonra iki tıklamayla rota alınıyor; ajan yerleşik tarayıcıda denedi (AOI17, AOI16, iki tarih, bölge dışı nokta). Ama sayfayı terminalsiz açmanın yolu bu laptopta çalışmıyor görünüyor (eksik 1). Belgedeki sayılar tuttu.

Bozma: 15 denemeden 4'ü testleri kırdı, 11'i kırmadı.

Eksikler:
1. **Çift tıklama büyük olasılıkla metin düzenleyici açar** (`README.md:64`). Bu laptopta `.sh` dosyasının varsayılan programı gedit, dosya yöneticisinde "çalıştır" ayarı yok. *Ayarlardan doğruladım; elle tıklanmadı.*
2. **Rota, tıklanan yerden uzakta başlayabiliyor ve sayfa bunu söylemiyor** (`web/app.py:69-72`). Nokta en yakın kavşağa taşınıyor. Hazır örneklerde bile: AOI16 2023-02-05'te B 1147 m, AOI04'te A 1384 m (bugün) ve 1323 m (2023) uzakta. *Ölçüp doğruladım.* Bölüm 5'teki bu üç A–B uzunluğu bu boşluğu içermez.
3. **Yükleme sürerken bölge değiştirilirse yanlış harita kalıyor** (`web/static/index.html:91-114`). Ajan tarayıcıda gördü: AOI04, hemen ardından AOI17 seçilince menü AOI17, harita AOI04 oldu. *Koddan doğruladım: eski istek iptal edilmiyor.*
4. **Sunucu hatasında sayfa "yükleniyor" yazısında kalıyor** (`index.html:97-98, 122`; `app.py` yalnız `ValueError` yakalıyor). Ajan tarayıcıda gördü. *Koddan doğruladım.*
5. Açık rota yoksa çizginin tamamı pembe; hangi parçanın temizleneceği görünmüyor. *API'nin yerini döndürmediğini koddan doğruladım.*
6. Testler asıl işlevi korumuyor: en güvenli rota, κ, tarih seçimi ve haritaya tıklama bozulunca testler geçiyor.
7. Panel "Kapalı 26", harita kutusu "Kapalı 14" diyor: biri iki yönü ayrı sayıyor. Sayfada açıklama yok.

**Sunum için:** AOI04 açılırken başka bölge seçmeyin, sayfa takılırsa yenileyin.

## Silinenler, kalanlar, disk

Boş disk (`df -h ~`): başta 17 GB, sonda 15 GB.

**Silinenler** (hepsi bu gece oluşturuldu):

| Ne | Boyut | Neden |
|---|---|---|
| `~/veri_kesif/hf` | 853 MB | Hugging Face önbelleği; veri `data/kate_cd` içinde kayıtlı |
| `inputs/kontrol/genis` | ölçülmedi | Yerini `genis1520` aldı |
| `~/veri_kesif/ms_myanmar` | boş klasör | İndirme yapılmadı |

**Kalanlar** (hiçbiri git'te değil):

| Ne | Boyut | Kaynak / neden |
|---|---|---|
| `data/kate_cd` | 427 MB | KATE-CD; T6 testi ve sızıntı kontrolü |
| `checkpoints/post_best.pth` | 119 MB | GitHub sürümü `yedek-2026-12-15` |
| `inputs/kontrol/genis1520` | 1,0 GB | Maxar kareleri; `sizinti_yogun kate` yeniden çalışsın diye. Gerek kalmazsa silinebilir |
| `inputs/kontrol` (öbür dosyalar) | 446 MB | Maxar 1 km kareleri (CC BY-NC 4.0) |
| `~/veri_kesif/ortam` | 453 MB | Ayrı Python ortamı (opencv, datasets) |
| `~/veri_kesif/kopya` | 94 MB | Denetim klonu; silinebilir |
| `~/veri_kesif/hotosm_tur`, `hotosm_mmr`, `blackshark`, `bright` | yaklaşık 5 MB | Bölüm 4 örnekleri; bağlantılar Bölüm 4'te |

Arka plan işleri bitti: toplu ölçüm (PID 92500, 92501), sızıntı kontrolü (92370), kutu taraması (94749). Web sunucuları kapatıldı. Uyku engeli (90352) 10 saat dolunca kendisi kapanır.

## Testler

| Ortam | Komut | Sonuç |
|---|---|---|
| Ayrı ortam | `env -u PYTHONPATH LC_ALL=C ~/veri_kesif/py -m pytest -q tests` | **71 passed** (T6 model testi dahil) |
| `disaster` | `env -u PYTHONPATH LC_ALL=C python -m pytest -q tests` | **1 failed**, 70 passed: `test_T6_karolama`, `No module named 'datasets'` |

`disaster`'daki hata bu gecenin kodundan değil. Paket `environment.yml`'de var, laptopta kurulu değil. Önceden model dosyası olmadığı için test atlanıyordu; dosya inince görünür oldu. Kart ortamı değiştirmeyi istemediği için kurulmadı.

## Yusuf ve Kuzey'in onayına: karar taslakları

Hiçbiri `KARARLAR.md`'ye yazılmadı.

1. **KATE-CD'nin Kahramanmaraş karoları eğitimden çıkarılsın.** `docs/sizinti_kate_maras_kutu.csv`'deki 135 karo train, validation ve test bölümlerinin üçünden de çıkarılır. Gerekçe: K-10 "Kahramanmaraş'ın tamamı eğitimin dışında" diyor, `scripts/train_bright.py` bu haliyle uymuyor. **Eğitim başladıysa önce bu konuşulmalı.** Liste alt sınır: kutunun görüntüsü olmayan yerleri aranamadı. Daha güvenli seçenek, KATE-CD'yi eğitimde hiç kullanmamak.
2. **`post_best.pth` ile Kahramanmaraş'ta alınan sonuçlar "bağımsız test" diye sunulmasın.** KATE-CD train bölümüyle eğitildiyse test sahasını görmüştür; nasıl eğitildiği önce doğrulanmalı.
3. **İkinci kontrol sahası Adıyaman olsun** (enkazsız taraf, 2023-01-18). O zaman Adıyaman da eğitimin dışında tutulmalı; BRIGHT Adıyaman'ı %100 kaplıyor.
4. **HOTOSM Türkiye bina işaretleri kontrol kaynağı olarak denensin** (3239 yıkık bina, ODbL). Eğitime girerse Kahramanmaraş poligonları dışarıda kalmalı.
5. **Yol uzunluğu tezde tek sayımla yazılsın.** Şu anki km sayıları çift yönlü yolları iki kez sayıyor: "77 km fark" yaklaşık 39 km, "45,5 km sıvılaşma" yaklaşık 25 km.
6. **"En kısa rota" adı "en ucuz rota" ya da "en hızlı rota" olsun mu?** Gecikme de sayıldığı için güvenli rota daha kısa çıkabiliyor (4200'e karşı 3704 m).
7. **Adım 7 ve 8'in eksikleri için ayrı bir düzeltme adımı açılsın.** Öncelik: `run_belirsiz` çökmesi, tıklanan nokta ile kavşak arasındaki uzaklığın gösterilmesi, geç gelen cevap ve sonsuz bekleme.
8. **Test boşlukları kapatılsın.** Öncelik: 20 m fay kuralı, sıvılaşma gecikme formülü, web'in eşik, çarpan, κ ve tarih ayarları.
