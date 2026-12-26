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
