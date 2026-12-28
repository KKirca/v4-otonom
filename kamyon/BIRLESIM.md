# Birleşim: hangi parça kimden, neden?

Tarih: 26 Aralık 2026. Kuzey'in kodu: `github.com/Meyusun/disaster-routing`, dal `otonom-kamyon`, `041598a` (değiştirilmedi). Bu belgedeki son sürüm `SAKIN` = C1 + C3 + C5 + C6. Dördüncü turda Kuzey'in düzeltmeleri ve iki güvenlik düzeltmesi eklendi, varsayılan artık `T4` ([RAPOR4.md](RAPOR4.md)). Bütün parçalar `beyin/ayar.py` içinde ayrı anahtarla açılıp kapanır; kapalıyken eski sonuçlar aynen çıkar.

## 1. Kim nerede güçlüydü? (ortak sınavdan)

| Konu | Güçlü olan | Kanıt |
|---|---|---|
| Konum hatası büyükken yolda kalmak | bizim | 0,6 m gezen hatada temiz varış: biz 111/120, Kuzey 84/120. Bizimki konumu kaldırımdan düzeltiyor; bu sınavda kaldırım noktaları yalnız bizim beyne verildi. Onunki yalnız uydu + teker kullanıyor |
| İlk sokak kapalıyken dönebilmek | Kuzey | "ilk" türünde, 0,3 m hatada: Kuzey 4/4, biz 0/4 |
| Geçici engeli "kapalı" sanmamak | Kuzey | "geçici" türünde, iki hatada toplam: Kuzey 0 yanlış, biz 4 yanlış |
| Yokuşta yolu engel sanmamak | Kuzey | %6'ya varan yokuşta, geliştirmede: onun yöntemiyle 10/10, bizim eski eşikle 0/10 |
| Süre | bizim | ikisinin de vardığı 222 yolculukta biz ortalama 12 sn (7–17) daha hızlı |

## 2. Parçalar (geliştirme tohumları, 78 senaryo × 2 konum hatası)

| Parça | Temiz varış | Vardı | Çarptı | Yanlış kapalı | Teker dışı en çok | Süre farkı, ikisi de varınca (sn, %95) |
|---|---|---|---|---|---|---|
| eski (hiçbiri) | 146/156 | 150 | 0 | 4 | 0.14 m | – |
| C1 ileri-geri manevra | 152/156 | 156 | 0 | 4 | 0.14 m | +0 (+0 … +0) |
| C2 uzamsal izleme | 145/156 | 150 | 0 | 5 | 0.17 m | +1 (-1 … +5) |
| C3 zemin ayırma | 146/156 | 150 | 0 | 4 | 0.16 m | +1 (+0 … +2) |
| C4 geri mi, dönüş mü | 152/156 | 156 | 0 | 4 | 0.34 m | -2 (-4 … -1) |
| C5 14 sn bekleme (ek) | 150/156 | 150 | 0 | 0 | 0.11 m | +2 (+0 … +4) |
| C6 dar kavşak (ek) | 146/156 | 150 | 0 | 4 | 0.14 m | +0 (+0 … +0) |
| **Birleşik** (C1+C3+C4+C5+C6) | 156/156 | 156 | 0 | 0 | 0.23 m | +0 (-2 … +2) |

| Parça | Kimden | Karar | Neden |
|---|---|---|---|
| C1 İleri-geri manevra (Hibrit A*) | Kuzey, `sim/planla.py` → `beyin/manevra.py` | **AÇIK** | İlk sokak kapalıyken 6 koşunun 6'sını kurtardı. Engelin yanından manevrayla geçme kısmı bu sette hiç gerekmedi |
| C2 Gecikmeyi hesaba katan izleme | Kuzey, `sim/kontrol.py` → `beyin/surus.py` | **KAPALI** | Kazandırmadı. Bizim izleyici gecikmeyi zaten 0,2 sn ileriyi tahmin ederek karşılıyor |
| C3 Yokuşta zemin ayırma | Kuzey, `sim/algi.py` → `beyin/zemin.py` | **AÇIK** | Düz yolda fark yok, yokuşta belirleyici (Bölüm 3) |
| C4 Geri mi çıkmalı, dönmeli mi? | Fikir Kuzey'den (`surucu.py`), kod bizim yapıya göre yazıldı | **KAPALI** (son sürümde) | Geliştirme ölçütünü geçti ve yolculuğu 1–2 sn kısalttı. Ama geri geri çıkabilecekken manevrayı seçip gövdeyi kaldırımın üstüne sarkıtıyordu; bizim eski ölçümüzde 60/60 yerine 56/60, CARLA'da S3'te 3/5 aldı (kapalıyken 60/60 ve 5/5). İkinci sınavdan sonra kapatıldı |
| C5 "Kapalı" demeden 14 sn bekle (ek) | Kuzey, `BEKLE_KAPALI` | **AÇIK** | 4 yanlış "kapalı" bildirimini sıfırladı; bedeli yolculuk başına ortalama 2 sn |
| C6 Dar kavşaktan manevrayla dön (ek) | Bizim fikir, C1'in üstüne | **AÇIK** | Başka yol yoksa devreye girer; büyük kamyona Kahramanmaraş'ta yol açar (Bölüm 4) |

**Bizden kalanlar:** kaldırımla konum düzeltme, şerit haritası, rota servisi, tek hamlede geçiş planı, insan ve hareketli araç takibi, son an freni.

## 3. Yokuş

| En çok yokuş | Sabit 0,3 m eşiği: zemini engel sanma | Işınsal yürüyüş |
|---|---|---|
| %0 | %0.0 | %0.0 |
| %3 | %0.74 | %0.0 |
| %6 | %1.79 | %0.0 |

Sınav (20 yeni yolculuk, dalgalı arazi, gezen hata):

| Senaryolar | Konum hatası | Beyin | Vardı | Çarptı | Teker >0,30 | Teker >0,50 | Yanlış "kapalı" | **Temiz ≤0,30** | Temiz ≤0,50 | Çeviri yüzünden kalan | Ortak süre (sn) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Kuzey'in üreteci | 0,6 m gezen | Birleşik | 20/20 | 0 | 0 | 0 | 0 | **20** | 20 | 0 | – |
| Kuzey'in üreteci | 0,6 m gezen | Bizim (eski) | 0/20 | 0 | 0 | 0 | 20 | **0** | 0 | 0 | – |
| Kuzey'in üreteci | 0,6 m gezen | Kuzey'in | 20/20 | 0 | 5 | 2 | 1 | **15** | 18 | 0 | – |

## 4. Büyük kamyon Kahramanmaraş'a girebiliyor mu?

7,9 m'lik kamyonun girip çıkabildiği yol oranı (yalnız geometri; engel ve park etmiş araç yok, gövdeye 0,30 m taşma izni iki ölçümde aynı):

| Harita | Kamyon | Tek hamleyle | İleri-geri manevrayla | Üst sınır (her yerde dönebilseydi) |
|---|---|---|---|---|
| Kahramanmaraş | 7,9 m | %5,8 | **%31,7** | %80,4 |
| Kahramanmaraş | 5,2 m | %53,0 | **%77,6** | %80,4 |
| Türkoğlu | 7,9 m | %9,8 | **%79,4** | %82,8 |
| Türkoğlu | 5,2 m | %75,3 | **%81,8** | %82,8 |

Aramanın bulduğu dönüşlerin çoğu geri gitmeden, geniş açılarak yapılıyor. Yani kazancın bir kısmı "geri vites"ten değil, daha serbest aramadan geliyor.

Kâğıt üstünde değil, sürerek: tek hamleyle hiç ulaşılamayan 20 hedefin 13'üne son sürüm vardı, eski beyin hiçbirine (`sonuclar/dar_yolculuk_sakin.csv`; önceki sürüm başka 20 hedefte 9).

## 5. Son sınav

Üç sınavın tam tabloları: [RAPOR3.md](RAPOR3.md), Bölüm 4. Son sürüm: 240 yeni koşuda birleşik **239**, eski beynimiz 222, Kuzey'in sistemi 201 temiz varış (teker ölçüsü). Gövde ölçüsüyle 231, 221, 91. Üçünde de çarpma yok.

CARLA'da büyük kamyonla S1, S2, S3: 5/5, 5/5, 5/5, çarpma 0.

## 5b. Dördüncü turda eklenenler (`T4`)

| Parça | Kimden | Neden |
|---|---|---|
| 90 sn kıpırdamayan kamyon durur ve bildirir | Kuzey, `kamyon-ortak` (`BEKLE_EN_COK`) | Sonsuza kadar beklemesin |
| 3,1 m'den dar yere manevrayla da girilmez | Kuzey, `kamyon-ortak` (`gecit`, `_dar`) | İki yanda en az 0,3 m pay |
| Geri giderken eski iz noktası silinir | bizim hata, bizim düzeltme | Kamyon çizgiden kopup enkaza çarpıyordu |
| İnsan için tam fren | bizim hata, bizim düzeltme | İlk son sınavda yayaya çarptı |

## 5c. Beşinci turda eklenenler (`T5`)
Hepsi Kuzey'in yaya denemesinin bulgularına dayanır; kod bizim. Ayrıntı ve sonuçlar: [RAPOR5.md](RAPOR5.md).

| Parça (anahtar) | Neden |
|---|---|
| Hafif bağlantı alçak noktaları da verir (`alcak_hafif`) | Yatan insan hafif simülatörde görünmüyordu |
| Son 8 taramanın 5'i (`say8`) | Tek kaçırma sayacı siliyordu, engel geç doğrulanıyordu |
| "Yatan insan olabilir" (`yatan`) | Yanından gerçekte en az 0,8 m ve en çok 1,5 m/s |
| Son güvenlik yayayı ve aracı görür (`guvenli_yaya`) | Yakından koşana geç fren yapıyordu |
| Görüşü kapatan enkazın yanından yavaş (`kapali_gorus`) | Arkasından insan çıkabilir |
| Gecikme virajda bir kez sayılır (`gecikme_tek`) | Virajda sapmayı büyütüyordu |

**Kuzey'den bilerek alınmayan:** durup dönen yayaya çarpan davranış.

## 6. Sınırlar
- Manevra araması uzun sürebiliyor (bulamazsa 10–20 sn, birkaç deneme arka arkaya). Benzetim saati bunu saymıyor; kamyon o sırada duruyor. Gerçek araçta hızlandırmak gerekir.
- Manevrada gövde kaldırımın üstüne planda en çok 0,6 m sarkabilir (tekerler yolda; ölçülen en büyük değer 1,0 m). Kaldırımdaki insan bu izinle birlikte ayrıca düşünülmeli.
- Kuzey'in sürücüsüne bizim konum düzeltmemiz eklenmedi. Eklenirse 0,6 m hatadaki farkın büyük kısmı kapanabilir; bu denenmedi.
