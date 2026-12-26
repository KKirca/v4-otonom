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
