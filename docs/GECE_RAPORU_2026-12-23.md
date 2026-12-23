# Gece raporu, 2026-12-23

Dal: `kesif-gece` (`origin/v4` `296bdb1` üzerinden). Görev kartı: `GOREV_GECE_KESIF.md`.

## Durum listesi

| Bölüm | Durum | Sonuç |
|---|---|---|
| 0. Hazırlık ve izin provası | bitti | Bütün izinler çalıştı; yalnız Zenodo komutla okumayı reddediyor (HTTP 403). |
| 1. Eğitim verisi sızıntı kontrolü | sürüyor | |
| 2. Toplu rota ölçümü | bitti | 54.000 rota ölçüldü: EMSR R=25 ile çiftlerin %86,8–97,9'unda açık rota kaldı, ortalama uzama 108–370 m. |
| 3. İkinci kontrol sahası | başlamadı | |
| 4. Veri seti taraması | başlamadı | |
| 5. Web sayfası üç bölgede | başlamadı | |
| 6. Bitmiş adımların denetimi | başlamadı | |

Başlangıçta boş disk: 17 GB (`df -h ~`).

## Bölüm 0: Hazırlık

- Uyku engeli: `systemd-inhibit --list` çıktısında `gece-isi`, `sleep:idle`, `block` (PID 90352, 10 saat).
- Ayrı ortam `~/veri_kesif/ortam`: opencv 5.1.0, datasets 5.2.0. `disaster` ortamına paket eklenmedi.
- Hugging Face HTTP 200, GitHub HTTP 200, Maxar HTTP 206, Zenodo **HTTP 403** (`curl`). Zenodo'nun engeli aşılmaya çalışılmadı.
- `post_best.pth` indirildi, SHA256 `SHA256SUMS.txt` ile aynı (`b563b904…`).

## Bölüm 2: Toplu rota ölçümü

Komut: `LC_ALL=C python -m scripts.toplu_olcum --aoi <AOI> --tarih <bugun|2023-02-05>`. Tablolar: `docs/OLCUM_TABLOLARI.md`.
Grafikler `outputs/toplu_*.png` (git'te yok).

- Ön kontrol (`--dene`): A→B hasarsız 4270 m, EMSR R=25 4522 m. İkisi de bilinen değer.
- 3 bölge × 2 harita × 9 durum × 1000 çift = 54.000 satır. Altı dosyanın hepsinde 1000 çift ve çift başına 9 satır var. Hiçbir çiftte EMSR'li rota hasarsızdan kısa çıkmadı.
- Bütün haritalar indi, ikinci denemeye gerek kalmadı.

Öne çıkanlar (`docs/OLCUM_TABLOLARI.md`):

| Ölçü | AOI17 bugün / 2023 | AOI16 bugün / 2023 | AOI04 bugün / 2023 |
|---|---|---|---|
| Açık rota, EMSR R=25 | %97,9 / %86,8 | %95,9 / %95,9 | %96,7 / %96,7 |
| Açık rota, + fay | %97,9 / %86,8 | %93,2 / %81,8 | %96,7 / %96,7 |
| Ort. uzama, EMSR R=25 | 112 m / 116 m | 108 m / 144 m | 313 m / 370 m |
| Belirsiz yol, + fay + sıvılaşma | 75 m / 156 m | 166 m / 155 m | 90 m / 99 m |
| Belirsiz yol, en güvenli κ=3 | 29 m / 79 m | 41 m / 37 m | 18 m / 23 m |

- **Hangi haritanın kullanıldığı sonucu değiştiriyor.** AOI17'de açık rota oranı deprem günü haritasında 11 puan daha düşük.
- Fay katmanı yalnız AOI16'da etkili. AOI17 ve AOI04'te hiçbir yeni kenar kapatmıyor.
- Sıvılaşma katmanı yalnız AOI17'de anlamlı. AOI04'te etkisi sıfır, çünkü oradaki en büyük değer 0,093, 0,10 eşiğinin altında (raster kutu okuması). AOI16'da yalnız güney sınırındaki 4 kenar eşiği geçiyor (0,115; `sivilasma_degerleri`).
- κ büyüdükçe belirsiz yol azalıyor, rota uzuyor. κ=3'ten κ=10'a geçmenin kazancı küçük.

Dikkat: Uzama ve risk yalnız açık rotası olan çiftlerin ortalamasıdır. AOI16'nın 2023 haritasında fay eklenince ortalama uzunluğun düşmesi (2117 → 1810 m) bundandır: fay yüzünden açık rotası kalmayan 141 çiftin hasarsız ortalaması 3742 m, kalanlarınki 1669 m. "Belirsiz" işareti her durumda R=25 ile konuldu.
