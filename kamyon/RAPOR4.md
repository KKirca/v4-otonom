# Dördüncü tur raporu

26 Aralık 2026. Hepsi **simülasyondadır**; gerçek araçta denenmedi. Ölçütler ölçümden önce yazıldı: [OLCUTLER4.md](OLCUTLER4.md). Bu turda yeni özellik eklenmedi.

> **Düzeltme (27 Aralık 2026, tur 5).** Bu sınavlarda iki sürücünün algılayıcıları **aynı değildi**: lidar, hız, dönme hızı, yön ve konum ikisine de verildi, ama **kaldırım noktalarını yalnız bizim beyin aldı** (`ortak/bizim.py`). Kuzey'in sürücüsüne verilmedi. 0,6 m konum hatasındaki fark bu yüzden yalnız "sürücü farkı" değildir. Ayrıca hafif simülatörün bağlantısı bizim beyne **alçak noktaları vermiyordu**: 30 cm'den alçak cisim, yani **yatan insan, bu sınavlarda beynimize görünmüyordu**. Sınavlarda yatan insan da yoktu; "çarpma 0" sonucu yatan insan için bir şey söylemez. Ayrıntı: [RAPOR5.md](RAPOR5.md).

## 1. Kısaca
1. **Gerçek yıkık binalarla uydu kazancı görülmedi.** Kahramanmaraş'ın gerçek yıkıkları ve modelin gerçek işaretleriyle 1000 yolculukta yeni rota yöntemi uydusuz sürüşten kesin olarak iyi çıkmadı; oran %30 iken kesin olarak yavaştı.
2. **Kuzey'in beş düzeltmesi:** ikisi bizde zaten doğruydu (test eklendi), ikisi eklendi (90 saniye kuralı, 3,1 m sınırı), birinde kusur bulundu ama kod istek gereği değişmedi (gecikme).
3. **İki güvenlik hatası bulundu ve düzeltildi:** yaya için zayıf fren (iki çarpma) ve geri giderken çizgiden kopma.
4. **Son sınav:** yeni sürüm 239/240, eski birleşik 239/240, Kuzey 203/240 temiz varış; çarpma yok. **Hedefe varma sayısı birbirine yakın: 239, 239 ve 236.** Fark yolun ne kadar içinde kalındığında ve yalnız büyük konum hatasında; o hatada kaldırım noktalarını yalnız bizim beyin alıyor.
5. **Kuzey'in 25 senaryosu, onun hakemiyle:** 10/10, 8/10, 5/5; üç eşik de tuttu.

## 2. Gerçek yıkık binalarla uydu yarışı
Tablo ve ayrıntı: [RAPOR3.md](RAPOR3.md), Bölüm 2. Kısası: Kahramanmaraş'ın gerçek yıkıkları ve hasar modelinin gerçek işaretleriyle 1000 yolculukta yeni rota yönteminin **kazancı görülmedi**. Kapanma oranı %30 iken uydusuz sürüşten kesin olarak yavaş (+13 sn; +4 … +22). Sınır: tek şehir, tek deprem; yolun kapanıp kapanmadığı hâlâ varsayım.

## 3. Kuzey'in beş düzeltmesi
Kaynak: dal `kamyon-ortak`, `e5172b6`, `tests/test_sim_ortak.py`. Testler: `tests/test_tur4.py`.

| Düzeltme | Bizde sorun var mıydı? | Ne yapıldı | Kanıt |
|---|---|---|---|
| a. Kapalı yol doğru yola yazılsın | Hayır. Geliştirmede 186 bildirimin 186'sı doğru yola (36'sı dönüşten sonra, 6'sı kavşakta dururken). Bizde kapatma kavşak adıyla değil engelin konumuyla yapılıyor | Yalnız test (6 durum) | `sonuclar/bildirim_dogrulugu.txt` |
| b. Yarım kalan dönüş yeniden planlansın | Hayır. Manevra kesilirse aynı hedefe durduğu yerden en çok 3 kez yeniden arıyor | Yalnız test | test geçiyor |
| c. 0,2 sn gecikme | **Kısmen.** Öngörü var ve kamyon salınmadan çizgiye dönüyor. Ama virajda aynı gecikme iki kez sayılıyor: sapma öngörüsüz 0,035 m, bugünkü hâlde 0,12 m (rms) | Yalnız test istendiği için kod **değişmedi**; kusur testte "bilinen kusur" (xfail) olarak duruyor | `test_gecikme_ongorusu_virajda_sapmayi_kucultur` |
| d. 90 sn kıpırdamayan kamyon dursun | Evet. 45 sn'de yalnız yeniden düşünüyordu, sonsuza kadar sürebilirdi | Eklendi: durur, "ilerleyemiyor" diye bildirir, hiçbir yolu kapatmaz | 2 test |
| e. 3,1 m'den dar geçide girilmesin | Evet, ama yalnız birim testinde: manevra 2,9 m'lik geçitten geçen yol buluyordu. Senaryolarda eski sürüm de dar yere hiç girmemişti (0/236) | Eklendi: 3,1 m çaplı dairenin sığmadığı yol yeri manevrada dolu sayılır. Tek hamlede eskisi gibi 3,3 m | 5 test |

### Çalışırken bulunan iki güvenlik hatası
İkisi de eski sürümde (SAKIN) vardı, testleri yazılıp düzeltildi:
- **Yayaya çarpma.** İnsan için "dur" denince fren 2 m/s² ile sınırlı kalıyordu, kamyon 5 m/s² yapabildiği hâlde. İlk son sınavda E60016-insan senaryosunda iki kez çarptı. Artık tam fren yapıyor.
- **Çizgiden kopma.** Manevradan sonra geri giderken eski iz noktası silinmiyordu; yeniden planlanan yol önce ileri gidiyor, kamyon çizgiden kopuyordu. Kuzey'in koşucusunda bir geliştirme senaryosunda (`kapali_13`) böyle enkaza çarptı.

(c) için OLCUTLER4'teki kabul ("öngörü açıkken sapma daha küçük") **tutmadı**. Düzeltmesi tek satırdır (`beyin/surus.py`: eğriliği 0,15 sn ileriden okumamak), ama bütün sürüşü etkiler ve yeni sınav ister.

**Son çare kuralı** (modelin kapattığı yolu yine de denemek) bizde yoktur; bunun da testi var.

**Geliştirme seti:** ilk hâliyle 236 koşunun 236'sı temiz (SAKIN de 236/236; süreler birebir aynı). Fren düzeltmesinden sonra genel sette 156/156. Yeni 48 insan ve geçici engel koşusunda yeni sürüm 48/48, SAKIN 47/48 (bir yayaya çarptı). Kuzey'in koşucusunda 120 geliştirme koşusunun 116'sı vardı, çarpma yok.

## 4. Son sınav
İki kez koşuldu; ikisi de önceden yazılan ölçütle, ayrı yeni tohumlarla. Her sınav 120 senaryo × 2 konum hatası × 3 beyin.

| Sınav | Ölçü | Yeni sürüm (T4) | Eski birleşik (SAKIN) | Kuzey (041598a) | Karar |
|---|---|---|---|---|---|
| 1 (60000+) | vardı | 237/240 | 237/240 | 239/240 | |
| 1 (60000+) | temiz varış | 234/240 | 234/240 | 204/240 | **Kabul edilmedi:** T4 ve SAKIN aynı yayaya ikişer kez çarptı, Kuzey hiç çarpmadı |
| **2 (61000+)**, fren düzeltilmiş | vardı | **239/240** | 239/240 | **236/240** | |
| **2 (61000+)**, fren düzeltilmiş | temiz varış | **239/240** | 239/240 | 203/240 | **Kabul edildi:** çarpma üçünde de 0 |

"Temiz" = vardı, çarpmadı, teker yol dışına 0,30 m'den çok çıkmadı, geçilebilir yola "kapalı" demedi.

**İkinci (son) sınavın tablosu:**

| Beyin | Koşu | Vardı | Çarptı | Yanlış "kapalı" | 3,1 m'den dar yere giren | Temiz, teker ≤ 0,30 m (%95) | Temiz, gövde ≤ 0,50 m |
|---|---|---|---|---|---|---|---|
| **Yeni sürüm (T4)** | 240 | 239 | 0 | 0 | 0 | 239/240 = %99.6 (%97.7–99.9) | 231 |
| Eski birleşik (SAKIN) | 240 | 239 | 0 | 0 | 0 | 239/240 = %99.6 (%97.7–99.9) | 230 |
| Kuzey (041598a) | 240 | 236 | 0 | 0 | 0 | 203/240 = %84.6 (%79.5–88.6) | 86 |

Temiz varış (teker ≤ 0,30 m), kümelere göre (her biri 60 koşu):

| Senaryolar | Konum hatası | **Yeni sürüm (T4)** | Eski birleşik (SAKIN) | Kuzey (041598a) |
|---|---|---|---|---|
| bizim üreteç | 0,3 m beyaz | 60 | 60 | 60 |
| bizim üreteç | 0,6 m gezen | 59 | 59 | 38 |
| Kuzey'in üreteci | 0,3 m beyaz | 60 | 60 | 60 |
| Kuzey'in üreteci | 0,6 m gezen | 60 | 60 | 45 |

Süre farkı, ikisi de varınca, Eski birleşik (SAKIN) − T4: -2.5 (-6.8 … -0.1) sn, n=239

Süre farkı, ikisi de varınca, Kuzey (041598a) − T4: +9.8 (+2.8 … +15.8) sn, n=236

Yeni sürümün tek kalan koşusu S3_61004 (gezen hata): kamyon dar kavşakta art arda manevra denedi, açık yol bulamayıp çarpmadan durdu.

**Nasıl okumalı?**
- Yeni sürüm SAKIN'den daha çok yolculuk bitirmiyor; eklenenler güvenlik kuralları. Kazancı, yaya ve çizgiden kopma hatalarının giderilmesi.
- Kuzey'in sistemi de hedefe hemen hemen aynı sıklıkta varıyor (236, bizimki 239). Fark yalnız 0,6 m konum hatasındaki temiz varışta: 0,3 m hatada ikisi de 120/120. Bu karşılaştırmada kaldırım noktalarını yalnız bizim beyin aldı. Onun sistemi kaldırımdan konum düzeltmiyor ve bu hata için tasarlanmamıştı. Gövde ölçüsü de ona göre değil; onun sürücüsü gövdenin kaldırımın üstünden geçmesine bilerek izin veriyor.
- Birinci sınavda bulunan çarpma, "240 koşuda 0 çarpma" gibi sonuçların "hiç çarpmaz" demek olmadığını gösteriyor. Üçüncü turda yazdığımız sıfırlar da böyle okunmalı.

### Kuzey'in 25 basit senaryosu, Kuzey'in hakemiyle
Koşucu ve hakem onun `kamyon-ortak` dalındandır, değiştirilmedi. Yalnız sürücü bizimkiyle değiştirildi; onun algılayıcılarına yön (0,5° hatalı) ve kaldırım noktaları eklendi. Bir kez koşuldu (fren düzeltmesinden önceki sürüm; bu senaryolarda hareketli cisim yok).

| Aşama | Geçti | Eşik | Vardı | Çarptı | Dar geçide girdi |
|---|---|---|---|---|---|
| surus | 10/10 | ≥ 9 | 10 | 0 | – |
| gecme | 8/10 | ≥ 8 | 10 | 0 | 0 |
| kapali | 5/5 | ≥ 4 | 5 | 0 | 0 |

Üç eşik de tuttu. Kalan iki koşuda (4001, 4008) kamyon hedefe temiz vardı ama başka yoldan gitti, bu yüzden dar geçidi hiç görmedi ve "kapalı" bildirmedi. Neden: verilen rotada, 35° direksiyonla bizim planlayıcının tek hamlede almadığı dönüşler var.

### CARLA
Büyük kamyon (7,9 × 2,9 m), 0,6 m sabit konum hatası, Town01 ve Town02, tohum 63000–63004: **S1 5/5, S2 5/5, S3 5/5, çarpma 0**; gövde taşması en çok 0,28 m (`sonuclar/tur4_carla.csv`). Bu senaryolarda yaya yok.

## 5. Sınırlar
1. Hepsi benzetim. Hakemi biz yazdık; lidar benzetimi Kuzey'in, kaldırım benzetimi Yusuf'un kodundan.
2. Yaya senaryosu az: ikinci sınavda 3 tane (6 koşu). Yayalar düz yürüyor ve duran kamyona çarpmıyor. Kamyon en dar durumda yayadan 0,8 m önce durdu; bu pay küçük.
3. (c) maddesindeki gecikme kusuru duruyor.
4. 3,1 m sınırı 0,1 m'lik ızgarayla denetleniyor; birkaç santimlik fark olabilir.
5. Uydu verisiyle rota kazancı gerçek hasarda görülmedi (tek şehir, tek deprem).
6. Manevra araması bir yolculukta toplam 1 dakikaya kadar hesap isteyebiliyor; benzetim saati bunu saymıyor.

## 6. Sıradaki tek adım
**Kuzey'in bu dalı incelemesi.** İnceleme için en yararlı yerler: `beyin/karar.py` (manevra ve geri gidiş akışı), `tests/test_tur4.py`, `ortak/cekirdek.py` (hakem). Ondan sonra (c) maddesindeki tek satırlık gecikme düzeltmesi yeni bir sınavla denenebilir.
