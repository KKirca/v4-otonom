# Kararlar (gece çalışması, 26 Aralık 2026)

| No | Karar | Neden |
|---|---|---|
| 4 | Yol yüzeyi = şeritlerin birleşimi; kavşak köşeleri 3 m yarıçapla yuvarlatılır | Şerit birleşiminde köşeler sivri kalıyor; gerçek kavşakta köşe yuvarlaktır. Sınavlardan önce kararlaştırıldı |
| 5 | B'ye varış = B'ye 6 m'den yakın ve durmuş; B'nin karşı şeridinden gelmek de sayılır | Yeni rota B sokağına öbür uçtan girebilir. Sınavlardan önce kararlaştırıldı |
| 6 | Karşı şeritteki DURAN engeller geçiş planına katılır; doğrulanmamış (hareketli olabilir) noktalar varsa 40 m boşluk için beklenir | Trafik kapsam dışı ama hareketli araca karşı da güvenli olsun |
| 7 | CARLA kamyonu `vehicle.carlamotors.carlacola` (5,20 × 2,63 m, dingil 2,67 m) | Plan "şeride en rahat sığanı seç" diyor. Ölçülenler: european_hgv 7,94 × 2,89; firetruck 8,47 × 2,89; carlacola 5,20 × 2,63 m. Hafif simülatör 8,0 × 2,5 m'lik daha uzun (daha zor) kamyonla kaldı; beyin ölçüyü dışarıdan alır |
| 8 | CARLA'da çarpma = çarpma sensörü YA DA gövde kutusunun engel kutusuyla kesişmesi | Plandaki ölçütten daha sıkı. Kör sürüşte sensör 10/10 yakaladı (`sonuclar/enkaz_lidar.csv`). CARLA sınavlarından önce kararlaştırıldı |
| 9 | 0,3 m'den alçak molozlar (dirtdebris, brokentile, ironplank) enkaz olarak kullanılmadı | Lidarda görünmüyorlar (yükseklikleri 2–19 cm). Gerçek hayatta da bu bir kör nokta; RAPOR'da yazılır |
| 10 | CARLA'da trafik ışıkları dikkate alınmıyor, başka araç yok | Trafik kapsam dışı |
| 11 | Maraş yolculuklarında iki simülatörde de CARLA kamyonunun ölçüsü (5,2 m) | Aynı yolculuk iki simülatörde karşılaştırılabilsin |
| 12 | Denetimden sonra ek ölçümler yapıldı (`araclar/ek_olcum.py`); kod bunlara göre ayarlanmadı | Uydu farkı tek yolculuğa dayanıyordu; konum hatası ve eleme oranı bilinmiyordu |
| 13 | Konum düzeltme: beyin, lidarda görülen kaldırım kenarını haritadaki yol kenarına oturtup konum hatasını kestirir (`beyin/konum.py`) | Konum 0,6 m kayınca 20 yolculuğun 12'si yoldan taşıyordu. CARLA'da ölçüldü: kaldırım basamağı 11–15 cm, 9–20 m'de görülüyor, haritadaki kenardan ortanca ~10 cm dışarıda |
| 14 | Hakem her zaman GERÇEK konumla ölçer; kaymış konumu yalnız beyin görür | Beyin kendi hatasını saklayamasın |
| 15 | Maraş sahnesinin zemini: `SM_basketFloor` levhaları + uydu fotoğrafı dokusu; doku eşlemesi ikili desenle ölçüldü (u = 0,735 − 0,0444·y, v = 0,499 − 0,0444·x) | Paketteki modeller içinde düz olan ve dışarıdan doku alan tek zemin buydu |
| 16 | Bina izleri 2023-04-01 tarihli OSM'den | 2023-02-05 haritasında kutuda yalnız 107 bina vardı; Nisan'da 1914. İzler depremden sonra eski görüntülerden çizilmiş |
| 17 | Aşama 12'de adil rakip (b2: S7, yol kalmazsa işaretleri bırak) eklendi; ana yöntem c1, katsayı 0,7 | S7 tek başına yolculukların yarısını "yol yok" ile bitiriyordu; c1 ile c2 geliştirmede eşti, c1 daha basit |
| 18 | Yeni varsayılan rota yöntemi: c1 (olasılıklı) | Önceden yazılan kural: iki oran takımında da b2'den kötü değil, birinde açıkça iyi |
| 19 | Büyük kamyonda tek tavan lidarı yerine öne (64 halka) ve arkaya (32 halka) 2 m yükseklikte iki lidar | 8 m'lik tavan önünü gölgeliyordu; yakındaki alçak engeller görünmüyordu |
| 20 | "İnsan" sayılma kuralı: en çok 1 m geniş, 1–2 m boy; hareket edenin önünde durulur, hiç kımıldamayan için yavaş geçilir, 30 sn kımıldamayan artık "engel" sayılır | Yol kenarındaki direk ve kutular gereksiz bekletiyordu. Bedeli: yerde hareketsiz yatan insan "engel" sayılır |
| 21 | Alçak engel eşiği 12 cm; 10 cm'lik parçanın üstünden geçilebilir | Kaldırım yüksekliği CARLA'da 11–13 cm; daha düşük eşik kaldırımı engel sanıyor |
| 22 | Yan sokağı görme, varış aralığı ve döngüdeki üç düzeltme kapalı kaldı | Önceden yazılan ölçütü geçmediler |
| 23 | Tanıtım yolculuğu Aşama 16 ayarıyla (TUR3) sürüldü | Maraş yollarının CARLA'da üretilen hâlinde kaldırım parçaları yola taşıyor; alçak enkaz algısı orada haklı olarak duruyor |

## Aşama 9 ölçütü (kod yazılmadan önce, 26 Aralık 2026)

Geliştirme tohumları 0–99. Sınav tohumları **2000+**, bir kez koşulur, en çok 3 sınav. Kayma yönü tohumdan rastgele. Her satır düzeltme KAPALI da koşulur (karşılaştırma için, ölçüt değil).

| Sınav | Konum hatası | Ölçüt (düzeltme açık) |
|---|---|---|
| Hafif S1 | sabit 0,6 m | en az 18/20 |
| Hafif S2 | sabit 0,6 m | en az 18/20 |
| Hafif S3 | sabit 0,6 m | en az 8/10 |
| Hafif S2 | sabit 1,0 m | en az 16/20 |
| Hafif S2 | gezen hata: her eksende 0,6 m (std), 30 sn'de değişen, artı 0,5° açı hatası | en az 16/20 |
| Hafif S2 | 0 m (zarar vermesin) | en az 19/20 |
| CARLA S1, S2, S3 | sabit 0,6 m | 9/10, 8/10, 4/5 |
| Hepsi | – | çarpma 0 |

Ayrıca: kaldırım verisi verilmezse beyin eskisiyle birebir aynı davranır (eski sınav dosyaları yeniden koşuda aynı çıkmalı).
