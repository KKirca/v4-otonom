# Sınav sonuçları

## 1. Basit ortam (2026-12-26, bir kez, tohum 1000+)
Komut: `LC_ALL=C python -m sim.sinav --sinav`. Kod: `bed9b1b`. Ölçüt: `OLCUTLER.md`.

| Aile | Tür | Geçen / toplam | Çarpışma | Yanlış kapalı | En az boşluk (m) | Yol dışı en çok (m) | Ort. süre (s) |
|---|---|---|---|---|---|---|---|
| enkaz | gecici | 10 / 10 | 0 | 0 | 0,90 | 0,00 | 104 |
| enkaz | tek | 10 / 10 | 0 | 0 | 0,30 | 0,03 | 97 |
| enkaz | cift | 10 / 10 | 0 | 0 | 0,37 | 0,00 | 101 |
| enkaz | kose | 10 / 10 | 0 | 0 | 0,37 | 0,00 | 85 |
| enkaz | park | 10 / 10 | 0 | 0 | 0,53 | 0,00 | 95 |
| enkaz | cok | 10 / 10 | 0 | 0 | 0,29 | 0,00 | 123 |
| enkaz | insan | 10 / 10 | 0 | 0 | 0,98 | 0,00 | 88 |
| kapali | tek | 9 / 10 | 0 | 0 | 0,91 | 0,00 | 144 |
| kapali | dar | 10 / 10 | 0 | 0 | 1,04 | 0,00 | 162 |
| kapali | iki | 10 / 10 | 0 | 0 | 0,74 | 0,25 | 255 |
| kapali | ilk | 10 / 10 | 0 | 0 | 0,10 | 0,16 | 162 |
| kapali | cikmaz | 10 / 10 | 0 | 0 | 0,84 | 0,00 | 197 |
| surus | surus | 30 / 30 | 0 | 0 | 0,76 | 0,02 | 86 |

| Aşama | Sonuç | Eşik | |
|---|---|---|---|
| 2 sürüş | 30 / 30; en kötü koşuda ortalama sapma 0,13 m | 30 / 30; ≤ 0,30 m | GEÇTİ |
| 3 enkaz | 70 / 70 | ≥ 67 | GEÇTİ |
| 4 kapalı yol | 49 / 50 | ≥ 45 | GEÇTİ |

Kalan koşu K1015-tek: kamyon kapalı yolu doğru bildirdi, ama geri çıkıp yeni sokağa dönecek yer bulamadı ve güvenle durdu.

En dar an 0,10 m (kapali/ilk): ilk sokak kapalıyken yapılan dönüş manevrası. Basit ortamda değmedi, ama gerçek araç için pay yetersizdir.

### Dar geçit eğrisi (yalnız rapor, aynı 12 şehir)
| Boşluk (m) | Yanından geçti | Kapalı deyip başka yoldan vardı | Çarpışma | Varamadı |
|---|---|---|---|---|
| 2,7 | 7 | 5 | 0 | 0 |
| 2,8 | 10 | 2 | 0 | 0 |
| 2,9 | 11 | 1 | 0 | 0 |
| 3,0–3,6 (her biri) | 12 | 0 | 0 | 0 |

## 2. Basit ortam, ikinci sınav (2026-12-26, bir kez, tohum 2000+)
Sürücü ilk sınavdan sonra değiştiği için yeni tohumlarla yeniden ölçüldü. Komut: `python -m sim.sinav --sinav --ilk 2000`. Kod: `42331ba`. Ölçüt aynı.

| Aile | Tür | Geçen / toplam | Çarpışma | Yanlış kapalı | En az boşluk (m) | Yol dışı en çok (m) | Ort. süre (s) |
|---|---|---|---|---|---|---|---|
| enkaz | insan | 10 / 10 | 0 | 0 | 0,94 | 0,00 | 94 |
| enkaz | gecici | 9 / 10 | 0 | 0 | 1,00 | 0,51 | 103 |
| enkaz | tek | 10 / 10 | 0 | 0 | 0,38 | 0,00 | 97 |
| enkaz | cift | 10 / 10 | 0 | 0 | 0,32 | 0,00 | 97 |
| enkaz | kose | 10 / 10 | 0 | 0 | 0,26 | 0,00 | 95 |
| enkaz | park | 10 / 10 | 0 | 0 | 0,49 | 0,00 | 97 |
| enkaz | cok | 10 / 10 | 0 | 0 | 0,29 | 0,04 | 121 |
| kapali | tek | 10 / 10 | 0 | 0 | 1,13 | 0,00 | 147 |
| kapali | dar | 10 / 10 | 0 | 0 | 0,90 | 0,00 | 150 |
| kapali | iki | 10 / 10 | 0 | 0 | 0,81 | 0,00 | 232 |
| kapali | ilk | 10 / 10 | 0 | 0 | 0,92 | 0,00 | 158 |
| kapali | cikmaz | 10 / 10 | 0 | 0 | 0,91 | 0,00 | 203 |
| surus | surus | 30 / 30 | 0 | 0 | 0,81 | 0,00 | 86 |

Sürüş 30 / 30, enkaz 69 / 70, kapalı yol 50 / 50: üçü de **GEÇTİ**. Kalan E2001-gecici: kamyon yolu geçici kapatan aracın yanından manevrayla geçerken bir tekeri yolun 0,51 m dışına çıktı (sınır 0,30 m); hedefe çarpmadan vardı.

## 3. Kahramanmaraş, birinci ölçüm (2026-12-26, bir kez, çift 1000–1019, enkaz tohumu 1): KALDI
Komut: `python -m sim.maras --sinav`. Kod: `42331ba`.

| Kip | Geçen | Eşik | Vardı | Çarpışma | Yanlış kapalı bildirilen koşu | Bildirilen kapalı yol | |
|---|---|---|---|---|---|---|---|
| bilgisiz (Aşama 6) | 11 / 20 | ≥ 17 | 13 | 0 | 6 | 72 | **KALDI** |
| zincir (Aşama 7) | 12 / 20 | ≥ 16 | 12 | 0 | 4 | 54 | **KALDI** |

İki kipte de varılan 9 çiftte ortalama: bilgisiz 240 s ve 781 m, zincir 228 s ve 837 m.

Kalan 17 koşuda çarpışma yok. Nedenler (bir koşuda birden çok olabilir):
- Geniş yolda yalnız ±3 m yana kaçış deneniyordu; 15 m'lik yolda yer varken kapalı dendi (ör. 1003).
- Zincirde kamyonun bildirdikleri ile modelin işaretleri birleşince hiç rota kalmadı (1001, 1004, 1011, 1016).
- Süre sınırı (1500 s) çok sayıda kapalı yol denenirken doldu.
- Dar köşede ya da manevrada teker yolun 0,32–0,39 m dışına çıktı (sınır 0,30 m).

## 4. CARLA 0.9.16, birinci ölçüm (2026-12-26, bir kez, tohum 1000–1009): GEÇTİ
Komut: `python -m sim.carla_kosu --sinav`. Kod: `42331ba`. Town02_Opt, itfaiye kamyonu, etiketsiz lidar.

| Tür | Geçen | Eşik | Çarpışma | En az boşluk (m) | Yol dışı en çok (m) | En kötü koşuda ort. sapma (m) |
|---|---|---|---|---|---|---|
| surus | 10 / 10 | ≥ 8 | 0 | engel yok | 0,00 | 0,26 |
| enkaz | 10 / 10 | ≥ 8 | 0 | 0,32 | 0,00 | 0,44 |
| kapali | 9 / 10 | ≥ 8 | 1 | 3,71 | 1,12 | 0,50 |

Kalan kapali1003: kamyon yolu doğru bildirdi; geri çıkarken yaptığı ara manevrada yolun 1,12 m dışına taştı ve kaldırımdaki sabit bir nesneye 0,06 m/s ile değdi. Sonradan düzeltildi (`TASARIM.md`). "En az boşluk" yalnız konan molozu sayar.

## 5. Kahramanmaraş, son kod (2026-12-26, bir kez, çift 2000–2019, enkaz tohumu 2)
Komut: `python -m sim.maras --sinav --ilk 2000`. Kod: `c9b994b`. Ölçüt ve eşik birinci ölçümle aynı.

| Kip | Geçen | Eşik | Vardı | Çarpışma | Yanlış kapalı bildirilen koşu | Bildirilen kapalı yol | |
|---|---|---|---|---|---|---|---|
| bilgisiz (Aşama 6) | 15 / 20 | ≥ 17 | 15 | 0 | 2 | 71 | **KALDI** |
| zincir (Aşama 7) | 20 / 20 | ≥ 16 | 20 | 0 | 0 | 20 | **GEÇTİ** |

- Bilgisiz kipte kalan 5 koşunun hepsinde 1500 s süre doldu: kamyon 8–11 kapalı yolu tek tek kendisi keşfetti. İkisinde (2000, 2009) ayrıca geçilebilir bir yol kapalı sanıldı.
- Aynı 20 çiftte modelin işaretleriyle yola çıkan kamyon 71 yerine 20 kapalı yola rastladı ve hepsinde vardı. Fark 5 çift; bu sayıyla kesin sonuç sayılmaz (iki yönlü işaret sınaması p ≈ 0,06). Enkazın yayılması varsayımdır.
- İki kipte de varılan 15 çiftte ortalama: bilgisiz 347 s ve 1205 m, zincir 386 s ve 1522 m. Yani zincir kolay çiftlerde biraz daha uzun yoldan gider.
- **Son çare kuralı:** 20 zincir koşusunun 6'sında (2003, 2005, 2010, 2011, 2013, 2016) işaretlere göre açık rota kalmadı; kamyon modelin kapattığı yolları cezayla deneyerek vardı. Bu kural olmasa zincir en çok 14 / 20 olurdu. Yani modelin kapattığı bazı yollar bu dünyada geçilebilirdi.
- 40 koşuda en dar boşluk 0,24 m, teker yol dışı en çok 0,01 m.
- Örnek kayıt (2005, zincir): 20 kavşaklık rota → 154. saniyede engel → 168. saniyede "yol kapalı" (en geniş boşluk 1,6 m) → 80 m geri → 6 kavşaklık yeni rota → 281. saniyede varış, 1178 m. Resim ve video: `outputs/sim/maras_2005_zincir.*` (git dışı).

## 6. Basit ortam, son kod (2026-12-26, bir kez, tohum 3000+)
Komut: `python -m sim.sinav --sinav --ilk 3000`. Kod: `c9b994b`.

| Aile | Tür | Geçen / toplam | Çarpışma | Yanlış kapalı | En az boşluk (m) | Yol dışı en çok (m) | Ort. süre (s) |
|---|---|---|---|---|---|---|---|
| enkaz | cok | 10 / 10 | 0 | 0 | 0,31 | 0,01 | 123 |
| enkaz | insan | 10 / 10 | 0 | 0 | 0,74 | 0,00 | 92 |
| enkaz | gecici | 10 / 10 | 0 | 0 | 0,97 | 0,09 | 97 |
| enkaz | tek | 10 / 10 | 0 | 0 | 0,40 | 0,00 | 90 |
| enkaz | cift | 10 / 10 | 0 | 0 | 0,33 | 0,03 | 96 |
| enkaz | kose | 10 / 10 | 0 | 0 | 0,39 | 0,00 | 94 |
| enkaz | park | 10 / 10 | 0 | 0 | 0,53 | 0,00 | 94 |
| kapali | tek | 10 / 10 | 0 | 0 | 0,94 | 0,00 | 148 |
| kapali | dar | 10 / 10 | 0 | 0 | 1,00 | 0,00 | 152 |
| kapali | iki | 10 / 10 | 0 | 0 | 0,82 | 0,00 | 237 |
| kapali | ilk | 10 / 10 | 0 | 0 | 0,65 | 0,08 | 166 |
| kapali | cikmaz | 10 / 10 | 0 | 0 | 0,86 | 0,00 | 203 |
| surus | surus | 30 / 30 | 0 | 0 | 0,74 | 0,00 | 89 |

Sürüş 30 / 30 (en kötü koşuda ortalama sapma 0,20 m), enkaz 70 / 70, kapalı yol 50 / 50: üçü de **GEÇTİ**.

## 7. CARLA 0.9.16, son kod (2026-12-26, bir kez, tohum 2000–2009)
Komut: `python -m sim.carla_kosu --sinav --ilk 2000`. Kod: `c9b994b`.

| Tür | Geçen | Eşik | Çarpışma | En az boşluk (m) | Yol dışı en çok (m) | En kötü koşuda ort. sapma (m) | |
|---|---|---|---|---|---|---|---|
| surus | 10 / 10 | ≥ 8 | 0 | engel yok | 0,00 | 0,30 | **GEÇTİ** |
| enkaz | 10 / 10 | ≥ 8 | 0 | 0,39 | 0,02 | 0,46 | **GEÇTİ** |
| kapali | 9 / 10 | ≥ 8 | 0 | 3,75 | 0,00 | 0,50 | **GEÇTİ** |

Kalan kapali2006: kamyon yolu doğru bildirdi, kavşakta dönüş manevrasını tamamlayamadı ve güvenle durdu.

## Özet (son kod, `c9b994b`)
| Aşama | Ölçüm | Sonuç | Eşik | |
|---|---|---|---|---|
| 2 | sürüş | 30 / 30 | 30 | GEÇTİ |
| 3 | enkaz | 70 / 70 | 67 | GEÇTİ |
| 4 | kapalı yol | 50 / 50 | 45 | GEÇTİ |
| 5 | CARLA (sürüş, enkaz, kapalı) | 10, 10, 9 / 10 | 8'er | GEÇTİ |
| 6 | Kahramanmaraş, bilgisiz | 15 / 20 | 17 | **KALDI** |
| 7 | Kahramanmaraş, bütün zincir | 20 / 20 | 16 | GEÇTİ |

Son kodla yapılan 220 koşuda çarpışma yok.

**Ölçümden sonra görülen hata:** video için son kodla bir kez daha koşulan CARLA geliştirme senaryosu enkaz 3 kaldı: kamyon geçilebilir yolu kapalı bildirdi ve güvenle durdu (çarpışma yok). Aynı senaryo önceki sürümde geçmişti. Yani CARLA'daki 10 / 10, yanlış "kapalı" bildirimi hiç olmaz demek değildir. Sürücü, `OLCUTLER.md`'deki söz gereği bundan sonra değiştirilmedi. Bu koşu yukarıdaki 220'ye dahil değildir.

---

# Ortak düzen (dal `kamyon-ortak`, 26 Aralık 2026)
Yukarıdaki sonuçlar eski ayarın sonuçlarıdır ve değişmedi. Bu bölümün koşulları ve ölçütleri `OLCUTLER_ORTAK.md`'de; ölçüt ve senaryo dosyaları ölçümden önce gönderildi. Ham sayılar `sonuclar/*.csv`. Sürücü kodu `53eb909`'da donduruldu. **Hepsi simülasyondur; aşağıdaki senaryolarda çalıştı.** Birinci sınav geçtiği için ikinci ve üçüncü sınav yapılmadı.

## 8. Basit ortam sınavı (tohum 4000+, bir kez)
| Aşama | Geçti | Eşik | Çarpma | En yakın geçiş (m) | Engel yanında en çok (km/sa) | |
|---|---|---|---|---|---|---|
| surus | 10 / 10 | 9 | 0 | engel yok | – | **GEÇTİ** |
| gecme | 10 / 10 | 8 | 0 | 0,39 | 9,8 | **GEÇTİ** |
| kapali | 5 / 5 | 4 | 0 | 4,04 | – | **GEÇTİ** |

`gecme` içinde 7 geçilebilir ve 3 geçilemeyecek kadar dar engel vardı. Kamyon üç dar engelin hiçbirine girmedi, üçünü de bildirip öbür yoldan vardı. Bu üç engelde 1,56–2,71 m yer kalıyordu. 2,9–3,0 m'lik geçitlere kamyon bazen giriyor (`TASARIM.md`, geçit eğrisi); sınav o aralığı sınamadı.

## 9. CARLA 0.9.16, Town02 (tohum 4000+, bir kez)
Kamyon CARLA'nın itfaiye aracıdır (8,46 × 2,9 m), basit ortamdakinden 40 cm geniştir; bu yüzden geçme sınırı 3,5 m ve senaryolar ayrıdır.

| Aşama | Geçti | Eşik | Çarpma | En yakın geçiş (m) | Yol dışı en çok (m) | Engel yanında en çok (km/sa) | |
|---|---|---|---|---|---|---|---|
| surus | 10 / 10 | 9 | 0 | engel yok | 0,00 | – | **GEÇTİ** |
| gecme | 10 / 10 | 8 | 0 | 0,32 | 0,16 | **10,5** | **GEÇTİ** |
| kapali | 5 / 5 | 4 | 0 | 3,37 | 0,25 | – | **GEÇTİ** |

Bir koşuda (`gecme_4007`) engel yanında hız 10 sınırını 0,5 km/sa aştı. Bu ayrı bir geçme şartı değildi, ama koşula tam uyulmadı.

**Hız:** 617 saniye sürüşte ortalama **28,8** kare/sn; en düşük 5 saniyelik pencere **23,6**, en düşük 1 saniye 20,0 (eşik 10, **GEÇTİ**). Bu, tek bir yolculuk değil, aynı sunucuda arka arkaya 12 yolculuktur; aralardaki araç kurma süresi (toplam 13 s) sayılmadı. O sırada başka ağır iş çalışmıyordu.

## 10. Kahramanmaraş, ortak düzen (bir kez, enkaz tohumu 4)
Yol ağı, binalar ve yıkık binaların yeri gerçek. **Yola konan ek engeller bizimdir. Enkazın yola 1,0–9,4 m yayılması varsayımdır.** Bu ölçüm basit ortamdadır, CARLA'da değildir.

**Zincir (aynı 5 yolculuk, 4100–4104; uydu rotasının üstüne bizim koyduğumuz kapalı yol):**

| Bildirim ve yeni rota | Vardı | Çarpma | Güvenle durdu | Süre doldu |
|---|---|---|---|---|
| KAPALI | 0 / 5 | 0 | 5 | 0 |
| **AÇIK** | **4 / 5** (eşik 4, **GEÇTİ**) | 0 | 0 | 1 |

KAPALI hâlde 0 varış, engel yolu tümüyle kapattığı için beklenen sonuçtur. Kalan 4102: kamyon beş kapalı yol buldu ve 25 dakikası doldu.

**Son çare (aynı 20 çift, 4000–4019):**

| Son çare | Vardı (eşik 17) | Çarpma | Güvenle durdu | Süre doldu | Vardı ve yanlış bildirim yok |
|---|---|---|---|---|---|
| **KAPALI (varsayılan)** | **17 / 20, GEÇTİ** | 0 | 3 | 0 | 16 / 20 |
| **AÇIK** | **19 / 20, GEÇTİ** | 0 | 0 | 1 | 17 / 20 |

- Varış farkı 4003 ve 4017 çiftlerinden geliyor. KAPALI iken kamyon 4003, 4006 ve 4017'de "açık yol yok" deyip durdu (4003'te hiç hareket etmeden). AÇIK iken 4003 ve 4017'de vardı, 4006'da süre doldu.
- Aynı tohum iki koşuda birebir aynı sonucu vermiyor: son çarenin hiç kullanılmadığı altı çiftte süre en çok 23 s oynadı. Varış hiçbirinde değişmedi. Bu oynama eski kodda da vardı; nedeni bulunmadı.
- 20 çift azdır; 17 ile 19 arasındaki fark kesin kanıt sayılmaz.
- **Yanlış "kapalı" bildirimi:** 4016 ve 4017'de, iki hâlde de birer tane. Kamyon kavşakta gerçekten kapalı bir yolun 1–2 m yakınında durdu, engeli doğru gördü ama komşu yolun adıyla bildirdi. Kod dondurulduğu için düzeltilmedi. Son sütun bu yüzden daha düşük.

**Kahramanmaraş ölçümünün sınırları** (bağımsız denetimde çıktı):
- **Beş kuralın hepsi denetlenmedi.** Çarpma, yol dışı, varış ve yanlış bildirim denetlendi. 3,1 m'den dar geçide girip girmediği ve engel yanındaki hız ölçülmedi; CSV'deki `dar_gecide_girdi = hayir` ve hız `0.0` ölçüm değil, boş değerdir. Bir kapalı yolun bildirilmemesi de ayrıca aranmadı. Yukarıdaki "GEÇTİ"ler bu eksikle okunmalı.
- En yakın geçiş son çarede **0,25 m** (4016), zincirde 0,45 m; en çok yol dışı 0,13 m. 0,25 m, hedeflenen 0,3 m'nin altındadır.
- Zincir yolculukları rastgele değil, seçilmiştir: engel olmasa rota gerçekten açıktır ve engelden sonra başka bir yol vardır. 4 / 5, rastgele yolculukların oranı değildir.
- Kamyon başlangıçta yerini tam bilir ve gerçekte çıkışı olan bir sokakta durur; o sokak ona açık gösterilir.
- Zincirin senaryo dosyaları ölçümden dakikalar önce üretildi ama sonuçla aynı anda gönderildi. Dosyalar tohumdan birebir yeniden üretilebiliyor.

## 11. Kahramanmaraş yol ağı CARLA'da (OpenDRIVE)
| Ölçü | Sonuç | Eşik | |
|---|---|---|---|
| Yol hizası medyanı | 1,67 m | ≤ 2,0 m | **GEÇTİ** |
| Yol hizası p95 | 1,71 m | ≤ 2,5 m | **GEÇTİ** |
| En çok | 7,32 m | yok | – |

OSM çizgisi üstündeki 5327 noktadan ölçüldü. Şerit ortası yol ortasından zaten 1,7 m uzakta olduğu için bu değerler neredeyse kusursuz hizadır.

**Sürüş denemesi (ölçütü yoktu, engelsiz, 3 yolculuk): 3'te 1.** Harita CARLA'da açıldı (603 kavşak; yalnız yol yüzeyi, bina ve enkaz yok).

| Yolculuk | Sonuç | Süre (s) | Yol (m) |
|---|---|---|---|
| 1 | vardı, ama boş yolda birkaç kez takıldı | 351 | 327 |
| 2 | varamadı, süre doldu; boş yolu yanlışlıkla kapalı bildirdi | 600 | 352 |
| 3 | varamadı, haritaya ait bir cisme **çarptı** (`static.unknown`) | 560 | 519 |

Yani gerçek mahalle CARLA'da açılıyor ve yolları yerinde, ama kamyon orada henüz güvenilir sürülmüyor. Neden bulunamadı (`ENGELLER.md`). Bu çarpma bölüm 8–10'daki "çarpma yok" sayımına dahil değildir.
