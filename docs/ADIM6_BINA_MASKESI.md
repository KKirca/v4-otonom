# Adım 6: gerçek bina haritasıyla maskeleme (eğitim yok)

## 0) Ölçümden önce yazılan kurallar (2026-12-23, ölçüm yapılmadan; sonradan değiştirilmedi)

**Soru:** Tek görüntülü modellerin tahmini, gerçek hayatta bulunabilen bir bina haritasıyla maskelenirse
İslahiye'de BRIGHT maskesiyle elde edilen 0,38–0,51'in ne kadarı kalır?

**Veri:** yalnız İslahiye (125 karo, 3 Maxar sahnesi). Kahramanmaraş, KATE test, `negatif_kontrol.py`,
`inputs/` kullanılmaz. Eğitim yok. Varsayılan model değişmez.

**Modeller:** `post_best`, `bright_post_seed1`, `bright_post_uzun_seed2`, `bright_post_seed3`.

**Maskeler:** maskesiz; `osm_20230205`, `osm_20230220`, `osm_bugun`, `ms` (Microsoft); `bright` (üst sınır).
Her maske için pay 0, 3, 5 m. Maske dışında olasılık 0 yapılır; Dice'ın tanımı değişmez (maske dışında
kalan enkaz pikselleri kaçırılmış sayılır).

**Ölçüler:** piksel Dice/P/R @0,5; sahne dışı Dice; bina düzeyi P/R (`dr.teshis` ile aynı tanım, bina = BRIGHT
bileşeni, ortalama p > eşik).

**Sahne dışı seçim:** bir sahnede (harita, pay, eşik) Dice'ı en yüksek olan seçilir, diğer iki sahnenin
birleşiminde ölçülür. Üç sahne sırayla seçim sahnesi olur, üç değerin ortalaması "sahne dışı Dice ortalaması".
Harita seçimi yalnız BRIGHT dışı dört harita arasında yapılır. Eşikler 0,10–0,95 (0,05 adım).

**Ölçüt (karar sayısı):** model de seçim sahnesinde seçilir (4 model × 4 harita × 3 pay × 18 eşik), yani
hiçbir seçim ölçüm sahnelerine bakmaz. Bu sahne dışı Dice ortalaması **≥ 0,25 → "maske yeterli"**,
**< 0,25 → "maske yetersiz"**. Ayrıca her model ve her harita için (o harita sabit tutularak) aynı ölçü
raporlanır; bunlar ölçütü değiştirmez, yalnız açıklar.

**Harita karşılaştırması:** BRIGHT binası (etiket > 0 bileşeni, alanının en az yarısı Maxar'da) haritada
"var" sayılır eğer piksellerinin en az %30'u harita maskesinin içindeyse (pay 0; ayrıca pay 3 m ile).
Kayma: (a) karo başına BRIGHT ve harita maskelerinin çapraz korelasyonuyla bulunan sistematik kayma (±40 px,
en az 2000 bina pikseli olan karolar), (b) bina başına, en çok örtüşen harita poligonunun ağırlık merkezine
uzaklık.

## 1) Kısa sonuç

- **Maske yeterli.** Önceden yazılan ölçüt: sahne dışı Dice ortalaması ≥ 0,25. Ölçülen: **0,308**. BRIGHT maskesiyle tavan 0,438.
- Kazandıran harita **Microsoft**. OSM'nin üç tarihi de işe yaramıyor, çünkü yıkılan binaların çoğu OSM'de hiç yok.
- **Temiz karşılaştırma sayısı 0,334'tür** (`post_best` + Microsoft). Ölçüte giren üç seçimden ikisi (`bright_post_uzun_seed2`, `bright_post_seed3`) EBD görmüş modellerden geliyor ve EBD'nin 162 karosu İslahiye'de (`docs/SIZINTI_ISLAHIYE.md`). 0,308 bu yüzden tam bağımsız değil.

Bölüm 1–6, 2026-12-24'te `logs/bina_maske_rapor.md` tablolarından yazıldı. Ölçüm tekrarlanmadı, bölüm 0'a dokunulmadı.

## 2) Haritalar BRIGHT ile ne kadar uyuşuyor?

BRIGHT binası 4365: 4092 sağlam, 193 hasarlı, 80 enkaz. "Var" = bina piksellerinin en az %30'u haritanın içinde.

| Harita | Bina sayısı | Bütün binalar var (0 / 3 m) | **Enkaz** binası var (0 / 3 m) | Hasarlı var (0 m) | Karo kayması (ortanca) |
|---|---|---|---|---|---|
| OSM 2023-02-05 (deprem günü) | 23 | %0,5 / %0,5 | %0 / %0 | %1,0 | 3,97 m (15 karo) |
| OSM 2023-02-20 | 5.210 | %72,1 / %80,7 | %23,8 / %30,0 | %64,2 | 3,67 m |
| OSM bugün | 5.116 | %69,8 / %78,3 | %20,0 / %23,8 | %53,4 | 3,67 m |
| **Microsoft** | 4.982 | %70,4 / %80,6 | **%77,5 / %86,2** | %81,3 | 3,37 m |

- Deprem günü OSM'de İslahiye'de yalnız 23 bina vardı. O gün OSM ile süzme yapılamazdı.
- 2023-02-20 haritası bütün binalarda Microsoft kadar iyi, enkazda çok kötü. Bu haritanın yaklaşık yarısı Microsoft'tan aktarılmış; kalanı deprem sonrası görüntüden çizilmiş olabilir, bu durumda yıkık bina çizilmez. Bu açıklama doğrulanmadı.
- 217 OSM binasında `earthquake:damage` etiketi var. Kullanılmadı: hasar bilgisini cevaptan almak olurdu.

### Bugünkü OSM'den yıkık bina silinmiş mi?

Evet. 2023-02-20'de haritada olan binalardan bugün geometri olarak bulunmayanlar:

| BRIGHT sınıfı | 2023-02-20'de var | Bugün yok |
|---|---|---|
| enkaz | 19 | 3 (%15,8) |
| hasarlı | 124 | 21 (%16,9) |
| sağlam | 3.006 | 85 (%2,8) |

Hasarlı ve yıkık binalar sağlamlardan yaklaşık 6 kat sık silinmiş. Enkazda sayı az (3 bina), hasarlıda eğilim daha güvenilir. Güncel OSM, deprem senaryosunda geçmişi olduğundan iyi gösterir.

## 3) Eşik 0,5'te sonuçlar

Hücre: piksel Dice (P / R).

| Maske | post_best | bright_post_seed1 | bright_post_uzun_seed2 | bright_post_seed3 |
|---|---|---|---|---|
| maskesiz | 0,068 (0,04 / 0,45) | 0,157 (0,11 / 0,28) | 0,136 (0,09 / 0,33) | 0,119 (0,08 / 0,28) |
| OSM 2023-02-05, 3 m | 0,000 | 0,000 | 0,000 | 0,000 |
| OSM 2023-02-20, 3 m | 0,060 (0,09 / 0,05) | 0,048 (0,14 / 0,03) | 0,052 (0,12 / 0,03) | 0,032 (0,13 / 0,02) |
| OSM bugün, 3 m | 0,048 (0,07 / 0,04) | 0,038 (0,12 / 0,02) | 0,039 (0,10 / 0,02) | 0,028 (0,11 / 0,02) |
| Microsoft, 0 m | 0,359 (0,45 / 0,30) | 0,272 (0,52 / 0,18) | 0,308 (0,50 / 0,22) | 0,270 (0,55 / 0,18) |
| **Microsoft, 3 m** | **0,369 (0,36 / 0,38)** | 0,308 (0,46 / 0,23) | 0,344 (0,44 / 0,28) | 0,314 (0,50 / 0,23) |
| Microsoft, 5 m | 0,351 (0,31 / 0,41) | 0,314 (0,42 / 0,25) | 0,348 (0,41 / 0,30) | 0,324 (0,46 / 0,25) |
| BRIGHT, 0 m (tavan) | 0,507 (0,58 / 0,45) | 0,403 (0,69 / 0,28) | 0,448 (0,68 / 0,33) | 0,409 (0,77 / 0,28) |

`bright_post` sütunları bağımsız ölçüm değildir (EBD sızıntısı). Süzgeç recall'u düşürür: `post_best`'te 0,45'ten 3 m payla 0,38'e. Bina düzeyindeki değerler `logs/bina_maske_rapor.md` içinde.

## 4) Sahne dışı Dice (pay ve eşik bir sahnede seçilir, diğer ikisinde ölçülür; üç değerin ortalaması)

| Model | maskesiz | OSM 02-05 | OSM 02-20 | OSM bugün | **Microsoft** | BRIGHT (tavan) |
|---|---|---|---|---|---|---|
| post_best | 0,118 | 0,000 | 0,061 | 0,050 | **0,334** | 0,475 |
| bright_post_seed1 | 0,143 | 0,000 | 0,073 | 0,061 | 0,350 | 0,469 |
| bright_post_uzun_seed2 | 0,160 | 0,000 | 0,069 | 0,055 | 0,339 | 0,489 |
| bright_post_seed3 | 0,120 | 0,000 | 0,056 | 0,050 | 0,338 | 0,459 |

`post_best` + Microsoft tek tek: 0,312 / 0,355 / 0,335.

## 5) Ölçüt sonucu

Model, harita, pay ve eşik birlikte seçim sahnesinde seçildi:

| Seçim sahnesi | Seçilen | Seçim sahnesinde | Diğer iki sahnede Dice (P / R) |
|---|---|---|---|
| …8700 | post_best, Microsoft 3 m, 0,65 | 0,407 | 0,312 (0,449 / 0,240) |
| …8E00 | bright_post_uzun_seed2, Microsoft 5 m, 0,70 | 0,372 | 0,328 (0,477 / 0,250) |
| …7E00 | bright_post_seed3, Microsoft 5 m, 0,45 | 0,437 | 0,282 (0,402 / 0,217) |
| **Ortalama** | | | **0,308 ≥ 0,25 → maske yeterli** |

Aynı seçim BRIGHT maskesiyle: 0,438.

## 6) Microsoft haritası depremden sonra mı çizildi?

`scripts/ms_silinme.py`, tablo `logs/ms_silinme.md`. Kahramanmaraş'a bakılmadı.

- **Yayın:** kullandığımız dosyalar 2026-02-03 paketinden (`dataset-links.csv`, yükleme tarihi 2026-02-23).
- **Görüntü tarihi:** bina başına verilmiyor. README bütün set için "2014–2024" diyor. Türkiye için iki büyük ekleme yazılı: 2022-11-16 (13 milyon, 2015–2022 görüntüleri) ve 2025-02-28 (5,8 milyon, 2017–2024 görüntüleri, yani deprem sonrasını da içerebilir).
- **İpucu:** üç şehirdeki bütün binalarda `confidence = -1`. README'ye göre bu, 2023-12-01'den önce yayımlanmış bina demek; yani 2025 eklemesi değiller. Büyük olasılıkla 2022-11-16 sürümündendir, ama kesin tarih kanıtlanamadı.

| Şehir | Enkaz var (0 / 3 m) | Hasarlı var (0 / 3 m) | Sağlam var (0 / 3 m) |
|---|---|---|---|
| İslahiye (80 enkaz) | %77,5 / %86,2 | %81,3 / %89,1 | %69,7 / %80,1 |
| Antakya (414 enkaz) | %87,2 / %96,6 | %85,9 / %94,5 | %73,9 / %88,0 |
| Osmaniye (64 enkaz) | %93,8 / %98,4 | %81,0 / %92,9 | %73,3 / %89,0 |

**Silinme izi yok:** yıkılan binalar haritada sağlamlardan daha az değil, daha çok bulunuyor. Buna karşılık süzgeç İslahiye'de enkaz binalarının %14'ünü baştan kaçırıyor (3 m payla).

## 7) Öneriler

1. Süzgeç olarak yalnız Microsoft haritası kullanılsın (K-12 bunu söylüyor). OSM bina süzgeci kullanılmasın.
2. Pay 3 m olsun; sonuç her zaman süzgeçli ve süzgeçsiz, recall ile birlikte verilsin.
3. Haritada olmayan binalar için sistem "enkaz yok" değil "bilinmiyor" desin (K-8 ile uyumlu).
