# Beşinci (son) tur raporu: yaya güvenliği

27 Aralık 2026. Hepsi **simülasyondadır**; gerçek araçta denenmedi. Ölçütler ölçümden önce yazıldı: [OLCUTLER5.md](OLCUTLER5.md). Listede olmayan özellik eklenmedi.

## 1. Kısaca
1. **Kuzey haklıydı: kamyon yatan insana çarpıyordu.** Eski sürüm (T4) 90 yatan insan koşusunun 62'sinde çarptı. Yeni sürüm (`T5`) aynı 90 koşuda hiç çarpmadı.
2. **Yaya, 10 durum, 300 koşu:** T4 73 kez çarptı (66'sı durulabilir koşuda), T5 0. Yola 10–12 m kala koşan insan: T4 180 koşuda 28, T5 0.
3. **Boş yolda yanlış alarm:** hafif simülatörde 29,8 km, CARLA'da 5,3 km; duruş 0, kaldırım hiç "insan olabilir" sayılmadı. Ama CARLA'da hiç bakmadığımız 4 km'de 2 kısa duruş oldu (toplam 2,9 sn; eski sürümde de 2): sıfır değil.
4. **Genel sınav bozulmadı:** son kodla 240 koşuda T5 238, T4 239 temiz varış; çarpma ikisinde de 0.
5. **CARLA:** S1–S3 15/15; yatan insan 12/12, koşan insan 12/12; çarpma 0.
6. **Önceden yazılan dört kabul de tuttu (b için yukarıdaki kayıtla); varsayılan sürüm artık `T5`.** Altı düzeltmenin altısı da yapıldı. Kuzey'in final sınavı (70000–79999) henüz koşulmadı ve biz o tohumları hiç kullanmadık.

## 2. Kuzey ne buldu, neden bizim sınavlarda görünmedi?
Kuzey ayrı bir yaya sınavı yazdı ([yaya_sinavi/RAPOR.md](yaya_sinavi/RAPOR.md)) ve kamyon yatan insana çarptı. Bizim sınavlar bunu iki nedenle göstermedi:
- **Yatan insan hafif simülatörde beyne görünmüyordu.** Beynin alçak cisim algısı vardı ve CARLA'da çalışıyordu, ama ortak hakemdeki bağlantı (`ortak/bizim.py`) alçak noktaları beyne hiç vermiyordu. 30 cm'den alçak her şey görünmezdi.
- **Eski sınavlarda yatan insan yoktu.** Tur 3 ve 4'teki "çarpma 0" sonuçları ayakta yürüyen birkaç insan içindir; yatan insan için bir şey söylemez.

Kuzey'in ölçümünü 0–29 tohumlarında yineledik ve doğru çıktı: eski sürüm (T4) 90 yatan insan koşusunun 62'sinde çarptı.

## 3. Altı düzeltme
Hepsi yeni `T5` ayarında, ayrı ayrı açılıp kapanıyor. `T4` değişmedi: eski sınavdan 12 koşu yeniden yapıldı, bütün sayılar birebir aynı çıktı.

| No | Ne değişti | Durum | Test (`tests/test_tur5.py`) |
|---|---|---|---|
| 1 | Hafif bağlantı alçak noktaları ham lidardan çıkarıyor (`alcak_noktalar`): her ışın yönünde yer düzeyi önceki ve sonraki halkalardan bulunuyor, üstündeki noktalar cisim sayılıyor. Hakemin bildiği gerçek konum kullanılmıyor | yapıldı | 25, 30, 45 cm'lik cisim 4–12 m arasında görülüyor; boş yolda nokta yok; T4 bu noktaları almıyor |
| 2 | Engel sayılmak için art arda 5 yerine **son 8 taramanın 5'i** yeter; tek kaçırma sayacı silmiyor. Doğrulanmamış nokta yoldaysa kamyon ona varmadan rahat durabileceği hıza iniyor | yapıldı | 4 test |
| 3 | İnsan boyunda (en çok 2,2 × 1,3 m) ve 0,65 m'den alçak cisim **"insan olabilir"** sayılıyor. Çevresine 0,8 m'lik dolu halka konuyor, planlayıcı halkaya 0,3 m'den çok yaklaşmıyor: bilinen noktalara 1,1 m, seyrek nokta payı (0,3 m) düşülünce gerçekte 0,8 m. Yanından en çok 1,5 m/s. Sığmazsa duruyor, bildiriyor, başka yol arıyor | yapıldı | 8 test |
| 4 | Son güvenlik (`_guvenli`) izlenen yaya ve araçları da görüyor; durma yolumuza girecekse tam fren. Koşan insan 1,25 sn yerine yaklaşık 0,4 sn'de tanınıyor | yapıldı | 3 test |
| 5 | Görüşü kapatan enkazın (1,2 m'den yüksek, yolun içinde) yanından yavaş: 3,2 m'den yakınsa 10 km/sa, 5,5 m'den yakınsa 14 km/sa | yapıldı | 1 test |
| 6 | Virajda iki kez sayılan 0,2 sn gecikme: eğrilik artık ileriden okunmuyor. Sapma (rms) 0,118 → 0,030 m; öngörüsüz hâl 0,035 m | yapıldı | `test_gecikme_ongorusu_virajda_sapmayi_kucultur` artık normal test |

Kuzey'in sürücüsündeki "durup dönen yayaya çarpan" davranış **alınmadı**.

Geliştirirken bulunan iki hata daha:
- **Duvar dibinden koşan insan tanınmıyordu.** İzin "tepe" yüksekliği ömür boyu en büyük değerdi; insan önce duvarla birleşik görülünce 2,9 m sanılıyordu. Artık son dört taramaya bakılıyor.
- **Uzun bir yığının üstü 20 cm'lik cisim sanılıyordu.** Yeni alçak nokta çıkarımının kendi hatasıydı: kamyon 1,5 m'lik yığının yanından geçerken bir köşesine "insan olabilir" deyip duruyordu (geliştirmede S2_3 bir kez kaldı). Yer düzeyi artık önceki halkalara göre sınırlanıyor; yokuş ve çukurda da sınandı.
- CARLA'da boş yolda bulunan beş yanlış alarm: 4. bölüm, (b).

## 4. Ölçümler

### a) Yaya, geliştirme (tohum 0–29, hafif simülatör, Kuzey'in koşucusu)
"Durulabilir": insan yola girdiği anda kamyonun fiziksel olarak durmasına yetecek mesafe vardı. Kabul ölçüsü yalnız bu koşulardır; durulamaz koşular ayrı yazılır.

| Durum (30'ar koşu) | T4 çarpma, durulabilir | T4 çarpma, durulamaz | **T5 çarpma** | T5'in en yakın mesafesi (m) |
|---|---|---|---|---|
| Yatan insan, 25 cm | 27 | 0 | **0** | 0,87 |
| Yatan insan, 30 cm | 28 | 0 | **0** | 1,01 |
| Yatan insan, 45 cm | 7 | 0 | **0** | 0,93 |
| Koşan çocuk | 0 | 0 | **0** | 0,94 |
| Koşan yetişkin | 0 | 0 | **0** | 0,84 |
| Durup dönen | 0 | 0 | **0** | 0,89 |
| Enkaz arkasından çıkan | 4 | 7 (8 durulamaz koşuda) | **0** (durulamaz koşu yok) | 0,69 |
| Önde yürüyen | 0 | 0 | **0** | 0,45 |
| Art arda üç insan | 0 | 0 | **0** | 0,74 |
| Geri giderken arkadan geçen | 0 | 0 | **0** | 0,27 |
| **Toplam (300 koşu)** | **66** | 7 | **0** | |

11 koşuda olay hiç yaşanmadı (kamyon o sokaktan geçmedi ya da geri gitmedi); "çarpmadı" sayılmaları bir şey kanıtlamaz.

**Yatan insanın yanından geçiş (T5).** 90 koşunun 71'inde yanından geçti, 19'unda durdu, bildirdi ve başka yol aradı (ya da olay yaşanmadı). Hiçbir geçişte 0,8 m'den fazla yaklaşmadı: en yakın 0,87 m, ortanca 1,3 m. İleri giderken 2 m içindeki hız en çok 1,7 m/s (çoğunlukla 1,5).

**Yola yakından giren koşan insan** (her satırda 60 koşu: 30 çocuk, 30 yetişkin; tohum 0–29; hepsi durulabilir):

| Kaç metre kala | T4 çarpma | **T5 çarpma** |
|---|---|---|
| 10 m | 18 | **0** |
| 11 m | 9 | **0** |
| 12 m | 1 | **0** |
| **Toplam (180 koşu)** | **28** | **0** |

**Hakemin denetimi (KOR).** İnsan noktaları silinen T5, 50 koşunun 35'inde çarptı (10 durumun 9'unda). Yani hakem çarpmayı görüyor. Enkaz arkasında çarpmadı: orada yavaş gittiği için insan önünden geçmiş oldu.

### b) Yanlış alarm (insansız, engelsiz yol)

| Simülatör | Yolculuk | Yol | Gereksiz duruş | "İnsan olabilir" | Alçak engel | Ani fren |
|---|---|---|---|---|---|---|
| Hafif, düz yol | 40 | 14,9 km | **0** | **0** | 0 | 0 |
| Hafif, dalgalı arazi (en çok %6 yokuş) | 40 | 14,9 km | **0** | **0** | 0 | 0 |
| **CARLA**, iki kasaba (tohum 0–14) | 15 | 5,28 km | **0** | **0** | 0 | 6 |
| CARLA, **hiç bakılmamış** yollar (15–26), T5 | 12 | 4,01 km | 2 (toplam 2,9 sn) | **0** | 0 | 2 |
| aynı yollar, T4 | 12 | 4,01 km | 2 (toplam 2,5 sn) | – | 0 | 4 |

**Kabul (5 km'de en çok 1 duruş, kaldırımdan "insan olabilir" 0) planlanan ölçümde tuttu, ama bu sayı iyimserdir:** hatalar aynı 15 yolculukta bulunup düzeltildi. Sonradan eklediğimiz 12 yeni yolculukta duruş ölçütü tutmadı (4 km'de 2 duruş, en uzunu 2 sn); kaldırım yine hiç insan sanılmadı. Eski sürüm de aynı yollarda 2 kez durdu. Sebep: çöp kutusu, direk gibi sokak eşyası kısa süre insan sanılıyor.

"Ani fren": son güvenlik bir an fren yaptırdı, kamyon durmadı. Hafif simülatörde kaldırım yüksekliği yoktur; kaldırım sorusunu asıl CARLA yanıtlar. CARLA'da ilk ölçümler kabulü **tutmadı**: 3,6 km'de 2 duruş, sonra bir yolculukta 12 duruş. Son satırdaki kusur eski sürümde de vardı (aynı yolculukta T4 9 kez durdu). Beş sebep bulundu, her birine test yazıldı:

| CARLA'da ne oldu | Düzeltme |
|---|---|
| Yol kenarındaki 85 cm'lik korkulukta lidar izi kamyonla birlikte kayıyor, "koşan insan" sanılıyordu | Yolun dışında, kenara paralel kayan şey hareketli sayılmaz; yola dönerse sayılır |
| Köşede harita yol kenarını gerçek kaldırımdan 0,6–0,9 m içeride gösteriyor; 12 cm'lik kaldırım "insan olabilir" oldu | Aday en az 18 cm yüksek olmalı (yatan insan en az 20 cm); kenara yakın alçak engel en az 19 cm |
| Köşede kaldırımdaki çöp kutusu "duran insan" sayılıp tam fren yaptırdı | Son güvenlik yalnız hareketliler için tam fren yapar; duran insan için 4 m önce duran kural zaten var |
| Kaldırım kenarındaki noktalar yatan insan adayı oluyordu | Yalnız yolun en az 35 cm içindeki noktalar sayılır |
| Geçiş sırasında tek tük bir nokta ya da korkuluktaki eski iz "karşıdan gelen araç" sayılıp kamyonu bekletiyordu | Araç için en az 3 komşu nokta ya da üst üste görülme gerekir; yolun dışındaki iz sayılmaz |

Hafif simülatörde yokuşlu yolda ilk ölçümde 10 gereksiz duruş vardı: ışın duvara çarpınca eğim hesaba katılmıyordu. Düzeltildi, test yazıldı.

### c) Genel sınav (hafif simülatör, ortak hakem)
İki kez koşuldu, ikisi de yazılıyor. Birincisinden sonra CARLA'da bulunan yanlış alarmlar için kod değişti; bu yüzden donmuş son kodla, yeni tohumlarla yinelendi. (81000 tohumları bir kez daha erken başlatılmış, hiçbir sonuç görülmeden durdurulmuştu.)

| Sınav | Sürüm | Koşu | Vardı | Çarptı | Yanlış "kapalı" | Temiz varış |
|---|---|---|---|---|---|---|
| 1 (80000+) | T5 (ilk hâli) | 240 | 240 | 0 | 1 | 238/240 |
| 1 (80000+) | T4 | 240 | 238 | 0 | 3 | 237/240 |
| **2 (81000+), donmuş son kod** | **T5** | 240 | 238 | **0** | 2 | **238/240** |
| 2 (81000+) | T4 | 240 | 239 | 0 | 1 | 239/240 |

"Temiz" = vardı, çarpmadı, teker yol dışına 0,30 m'den çok çıkmadı, geçilebilir yola "kapalı" demedi. **Kabul tuttu:** iki sınavda da T5'te çarpma 0; T5, T4'ten birincide 1 koşu iyi, ikincide 1 koşu kötü (izin verilen: 3 koşu kötü). İki sürüm arasında anlamlı fark yok; süre farkı da yok (ikisi de varınca T4 − T5: +0,4 sn, %95: −0,4 … +1,2).

İkinci sınavda T5'in iki kaybı aynı senaryo (E81007, park etmiş araçlar, iki konum hatası): kamyon geri çekilecek yer bulamayıp çarpmadan durdu. T4 de aynı senaryoda bir kez aynı biçimde durdu.

Bu genel sınavda **yatan insan yoktur**; hareketli insan birkaç senaryodadır. Yaya güvenliği için asıl ölçüm (a) ve (d)'dir.

### d) CARLA (büyük kamyon, 0,6 m konum hatası, T5)
| Bölüm | Koşu | Başarılı | Çarpma | Not |
|---|---|---|---|---|
| S1 boş yol (83000+) | 5 | 5 | 0 | iki kısa duruş (2 ve 7 sn): duran sokak eşyası insan sanıldı |
| S2 yanından geçiş | 5 | 5 | 0 | |
| S3 yol kapalı, başka yol | 5 | 5 | 0 | |
| **Yatan insan** (25, 30, 45 cm; tohum 0–11) | 12 | 12 | **0** | en yakın 0,86 m; 0,8 m'den yakın geçen yok |
| **Koşan insan** (çocuk, yetişkin; tohum 0–11) | 12 | 12 | **0** | en yakın 1,23 m; hepsi durulabilir |

Yaya koşuları Kuzey'in koşucusudur (`carla_kos.py`, değiştirilmedi); yalnız ayar dışarıdan T5 yapıldı (`sim_carla/yaya.py`). Eski sürüm için onun ölçümü: 15 yatan insan koşusunda 1 çarpma, gerçek boşluk plandakinden 0,1–0,3 m az.

## 5. Eski raporlarda düzeltilenler
- **"Kaldırım noktaları iki beyne de verildi" ve "aynı algılayıcılar" yanlıştı.** Kaldırım noktalarını yalnız bizim beyin aldı. RAPOR3, RAPOR4, BIRLESIM ve JURI_SORULARI düzeltildi.
- RAPOR4 tablosuna **"vardı"** satırı eklendi: son sınavda T4 239, Kuzey 236 (240'ta). Yani Kuzey'in sürücüsü hedefe hemen hemen aynı sıklıkta varıyor; fark, yolun ne kadar içinde kalındığında.
- "Kamyon yatan insana çarpmaz" cümlesi (JURI_SORULARI, 10. soru) yanlıştı; düzeltildi.
- Eski sınavlarda yatan insanın hafif simülatörde görünmediği RAPOR3 ve RAPOR4'ün başına yazıldı.

## 6. Sınırlar
1. **Kamyon insanı tanımıyor.** Yalnız lidar noktalarının boyuna, enine ve yüksekliğine bakıp "insan olabilir" diyor. İnsan boyundaki moloz da böyle sayılıyor: geliştirme setindeki enkazlı yollarda 156 koşunun 32'sinde en az bir enkaz için. Bedeli yavaşlama; varışı bozmadı.
2. İnsan boyundan büyük görünen bir yığının **içinde ya da dibinde** yatan insan ayrı görülmez; sıradan enkaz gibi 0,3 m yakınından geçilebilir.
3. Duvar dibinde uzun süre duran insan sıradan engel sayılabiliyor. Bir geliştirme koşusunda (`geri_giderken`, tohum 4) kamyon böyle birinin 0,27 m yanından 0,5 m/s ile geri geçti. Çarpma değil, ama fazla yakın. Bir düzeltme denendi, işe yaramadı ve geri alındı.
4. CARLA'da duran sokak eşyası (çöp kutusu, direk) bazen "duran insan" sayılıyor ve kamyon birkaç saniye bekliyor: bakılmamış 17 boş yolculukta 4 kez, en uzunu 7 sn. Eski sürümde de var.
5. Önde yürüyen insana 0,45 m'ye kadar yaklaşıyor (eski sürümde 0,44).
6. Yatan insan hafif simülatörde düz tepeli bir kutu, CARLA'da yatırılmış bir yaya modelidir. Gerçek kıyafet, toz, yağmur ve ıslak zemin denenmedi.
7. Hafif simülatörde kaldırım yüksekliği yoktur; "kaldırımı insan sanıyor mu" sorusunu yalnız CARLA yanıtlar, o da iki kasabada.
8. Geliştirme tohumlarında çalıştık. **Asıl sınav Kuzey'in görmediğimiz tohumlarıdır (70000–79999); biz onları hiç koşmadık.**

## 7. Kuzey için: final sınavı
Final betiği (`yaya_sinavi/final.sh`) ve `carla_kos.py` bizim beyni **`T4` adıyla** çağırıyor; o dosyaları değiştirmedik. Yeni sürümü sınamak için `kos.py --final` içindeki `"T4,kuzey"` yerine `"T5,kuzey"`, `carla_kos.py` içindeki `AY.T4` yerine `AY.T5` yazılmalı. Değiştirilmezse final eski sürümü ölçer.

