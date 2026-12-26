# Dördüncü turun ölçütleri

26 Aralık 2026, 19:45. **Ölçümlerden önce yazıldı ve commit edildi; sonuca göre değişmez.** Geliştirme tohumları 0–99. Bu dosyadan önce yalnız dosya özeti (SHA256), parça sayısı ve koordinat sınırları okundu; hiçbir yarış koşulmadı.

## 1. A4: gerçek yıkık binalarla uydu yarışı

**Veri.** `maras_gercek_yikik.geojson` (117 parça, SHA256 `81d3d649…`; git'e girmez) ve modelin gerçek işaretleri (`maras.geojson`, 85 parça). Rastgele yıkık ya da rastgele işaret üretilmez.

**Eşleştirme.** Yarışın haritası Kahramanmaraş merkezinde 1 km'lik kare; merkezi 520 m'nin dışında kalan parça kullanılmaz, sayısı yazılır. Bir bina izi (OSM, 2023-04-01), bir yıkık parçayla kesişimi ikisinden küçüğünün alanının en az %30'uysa yıkık sayılır. Model işaretleri aynı kuralla eşlenir; birden çok işaret düşerse "kapat" üstündür. Hiçbir binayla eşleşmeyen yıkık parça ya da işaret, kendi çizgisiyle yeni bina olarak eklenir (yıkık parça ile işaret aynı kuralla birbirine de eşlenir). Eklenenlerin sayısı yazılır.

**Hâlâ varsayım olan:** yıkık binanın yolu kapatıp kapatmadığı. Yol başına tek zar (üçüncü turdaki model), oran %30, %40, %50, %60, %70; "belirsiz" sınıfı %9 sabit.

**Yarış.** Oran başına 200 yolculuk, tohum 50000–50199. Yöntemler: uydusuz, yedekli S7, yeni yöntem (katsayı 0,7, kapanma oranını doğru bilir), gerçeği bilen. Kamyonun bildiği model oranı önceden yazılı olandır: işaretlerin %47'si doğru, yıkıkların %65'i bulunuyor. Eşleştirmeden çıkan gerçek oranlar yalnız bilgi için yazılır, kamyona verilmez.
**Kesin** = eşleştirilmiş önyüklemenin %95 aralığı bütünüyle sıfırın bir yanında. **Bir kez** koşulur. Eşik yok. Sonuca bakıp ayar değiştirilmez.
**Sınır:** tek şehir, tek deprem, tek uydu görüntüsü. Aralıklar yalnız yolculuk ve zar rastlantısını kapsar; hasar haritasının kendisi değişmez.

## 2. Kuzey'in beş düzeltmesi (kaynak: dal `kamyon-ortak`, `e5172b6`)
Önce test yazılır. Bizde hata yoksa yalnız test kalır; varsa ayarla açılıp kapanan düzeltme eklenir. Başka özellik eklenmez.

| Düzeltme | Bizde nasıl ölçülür | Kabul |
|---|---|---|
| a. Kapalı yol doğru yola yazılıyor mu? | Geliştirme senaryolarındaki her bildirimde, kapatılan (kavşak dışı) şerit parçaları gerçekten engelli yolla karşılaştırılır: doğru / yanlış yol / hiçbir yol. Dönüşten sonra ve kavşakta dururken olanlar ayrıca sayılır | Yanlış ya da boş bildirim varsa düzeltilir; düzeltme sonrası sayı azalmalı, artmamalı |
| b. Yarım kalan dönüş | Manevra sırasında yolu engel kesince aynı hedefe, durulan yerden yeniden plan (birim testi) | test geçer |
| c. 0,2 sn gecikme | Öngörü açıkken ve kapalıyken izleme hatası (birim testi) | açıkken daha küçük |
| d. 90 sn kıpırdamama | Hiçbir durumda 90 sn'den uzun beklenmez; kamyon durur, "ilerleyemiyor" diye bildirir | test geçer |
| e. 3,1 m'den dar geçit | Tek hamlede eskisi gibi 3,3 m. Manevrada 3,1 m çaplı dairenin sığmadığı yol yeri dolu sayılır | 2,7 ve 2,9 m'lik geçide girmez, 3,5 m'liğe girebilir |

Son çare kuralı (modelin kapattığı yolu yine de denemek) KAPALI kalır; bunun da testi yazılır.
**Geliştirme şartı:** ortak geliştirme setinde (78 senaryo × 2 konum hatası) temiz varış SAKIN'den az, çarpma SAKIN'den çok olmamalı. Az olursa nedeni yazılır.

## 3. Son sınav
Kod dondurulur. Üç beyin: **yeni sürüm**, **eski SAKIN**, **Kuzey `041598a`**. Aynı hakem ve aynı ölçüler (OLCUTLER3.md, B): 120 yeni senaryo (iki üreteçten 60'ar, tohum 60000–60019) × 2 konum hatası.
- Ölçüler: temiz varış (teker ≤ 0,30 m) ve temiz varış (gövde ≤ 0,50 m), çarpma, yanlış "kapalı", süre. Ayrıca **3,1 m'den dar geçide girme** sayısı: Kuzey'in "dar" senaryolarında gövde, kapalı sayılan engel sırasını geçerse.
- **Yeni sürüm varsayılan olur, ancak ve ancak:** iki ölçüde de temiz varışı SAKIN'den en çok 2 koşu az ve Kuzey'inkinden az değilse, çarpması ikisinden de çok değilse. (2 koşuluk pay: d ve e güvenlik kurallarıdır, varışı artırmaz.) Değilse nedeni yazılır, SAKIN varsayılan kalır.
- Sınavdan sonra kod değişirse yeni tohumla (61000+, 62000+) yinelenir; en çok 3 sınav, hepsi yazılır.

**Kuzey'in 25 basit senaryosu** (`sim/senaryolar/surus|gecme|kapali_4000+`): yeni sürüm, Kuzey'in ortak koşulları (35°, 0,2 sn saf gecikme, 25 km/sa, lidar 40 m, 0,3 m konum gürültüsü) ve Kuzey'in ölçütüyle bir kez: çarpma yok; teker yol dışı ≤ 0,5 m; B kavşağına 9 m içinde, 600 sn'de; 3,1 m'den dar kesite girmez; yanlış "kapalı" yok ve kapalı yol bildirilir. Eşikler onun: surus ≥ 9/10, gecme ≥ 8/10, kapali ≥ 4/5.

**CARLA:** S1, S2, S3'ten 5'er, tohum 63000–63004, büyük kamyon, 0,6 m konum hatası. Şart: her birinde ≥ 4/5, çarpma 0.

## Ek (26 Aralık 2026, 20:35; aşağıdaki sınavlardan önce yazıldı)
- **Kuzey'in 25 senaryosu:** onun koşucusu sürücüye ilk rotayı da veriyor ve "kapalı yolu bildirmedi" kuralı bu rotayı varsayıyor. Bizim beyin de o rotayla başlatılır (ilk "kapalı" bildirimine kadar öteki sokaklar 50 kat uzun sayılır). Onun algılayıcılarına ortak sınavdaki gibi yön (0,5° hatalı) ve kaldırım noktaları eklenir. Geliştirme tohumlarında denendi, 4000+ tohumlar koşulmadı.
- **Beş düzeltmeye ek, hata düzeltmesi (b ile aynı konu):** geri giderken eski iz noktası silinmiyordu; yeniden planlanan geri yolu önce ileri gidiyor, kamyon çizgiden kopuyordu. Kuzey'in koşucusunda geliştirme tohumu `kapali_13` böyle çarptı. Testi yazıldı, düzeltildi (`iz_duzelt`). SAKIN'de bu hata durur; son sınavda eski sürüm olarak öyle koşar.

## İkinci son sınav (26 Aralık 2026, 21:05; koşulmadan önce yazıldı)
İlk son sınavda (tohum 60000+) yeni sürüm E60016-insan senaryosunda iki konum hatasında da **yayaya çarptı**. Neden: insan için "dur" denince fren 2 m/s² ile sınırlı kalıyordu; bu hata eski sürümde de var. Düzeltildi (`acil_fren`, tam fren), testleri yazıldı. Kod değiştiği için sınav yeni tohumlarla (**61000–61019**, iki üreteç) aynı ölçüler ve aynı kabul kuralıyla yinelenir. Karar son yapılan sınava göredir; hepsi yazılır.
