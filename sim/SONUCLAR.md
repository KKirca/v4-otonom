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
