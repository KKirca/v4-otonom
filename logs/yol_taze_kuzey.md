# Taze sınama: 181 yol parçası

Yöntem ve seçim kuralı ölçümden önce yazıldı (docs/YOL_KAPATMA.md, Bölüm 8). Betik: `scripts/yol_taze.py`.

## Uyum

İkisinin de karar verdiği 35 parçada uyum: 28 / 35.

| Yapay zekâ | Kuzey: açık | kısmen | kapalı | görünmüyor |
|---|---|---|---|---|
| acik | 10 | 2 | 0 | 0 |
| kismen | 2 | 0 | 2 | 0 |
| kapali | 1 | 0 | 18 | 0 |
| kararsiz | 4 | 0 | 0 | 0 |

## İlk 60: parça 48 işlendi

Yapay zekâ: kapali, Kuzey: kismen. İlk 60'ın seçim kuralı şimdi **S4** diyor.

| Seçenek | Kapalıyı yakalama | Açığı yanlış kapatma |
|---|---|---|
| S0 | 4 / 4 | 36 / 44 |
| S1-5 | 2 / 4 | 8 / 44 |
| S1-10 | 3 / 4 | 11 / 44 |
| S1-15 | 4 / 4 | 26 / 44 |
| S2 | 2 / 4 | 9 / 44 |
| S3 | 3 / 4 | 11 / 44 |
| S4 | 4 / 4 | 23 / 44 |
| B1 | 3 / 4 | 8 / 44 |
| B2 | 2 / 4 | 9 / 44 |
| B3 | 3 / 4 | 8 / 44 |
| B4 | 2 / 4 | 6 / 44 |

## Etiketle karşılaştırma, Kuzey'in kontrolünden sonra (BRIGHT yıkık binalarıyla)

Etiketler: 84 açık, 34 kısmen, 20 kapalı, 43 kararsız (karşılaştırmaya girmez).

| Seçenek | Kapalıyı kapattı | Kapalıya yalnız belirsiz dedi | Uyarısız kapalı | Kısmeni kapattı / belirsiz | Açığı yanlış kapattı | Açığa belirsiz dedi |
|---|---|---|---|---|---|---|
| S0 | 20 / 20 | 0 | 0 | 32 / 0 (34) | 65 / 84 | 0 |
| S1-10 | 18 / 20 | 0 | 2 | 23 / 0 (34) | 19 / 84 | 0 |
| S1-15 | 20 / 20 | 0 | 0 | 29 / 0 (34) | 38 / 84 | 0 |
| S3 | 18 / 20 | 0 | 2 | 23 / 0 (34) | 18 / 84 | 0 |
| S7 | 18 / 20 | 2 | 0 | 23 / 6 (34) | 18 / 84 | 20 |

**Önceden yazılan kuralın seçtiği: S7**

Ek şart (S7 kapalıların en az %80'ini kapatmalı): 18 / 20 = %90,0, **tuttu**.

## Kontrol edilmeyen etiketlerin belirsizliği

Kuzey 39 parçayı kontrol etti, 142 parçada etiket yalnız yapay zekânın. Aşağıda kontrol sonuçları kendi sınıflarının bütününe yayıldı (%95 aralık).

| Seçenek | Tahmini kapalı yol | Kapattığı kapalı | Uyarısız kapalı | Açığı yanlış kapatma |
|---|---|---|---|---|
| S1-15 | 36 (18 – 54) | %100 (%100 – %100) | 0 (0 – 0) | %57 (%32 – %80) |
| S7 | 36 (18 – 54) | %94 (%89 – %96) | 0 (0 – 0) | %36 (%14 – %61) |

Yeniden örneklemelerin %97 kadarında seçim kuralı S7 diyor.

## Rota sonuçları (yalnız rapor, seçimde kullanılmaz)

İslahiye merkezi, 1 km × 1 km, 1000 çift, tohum 0. Etiketlerden bağımsızdır.

| Bina kaynağı | Seçenek | Kapanan yol | Belirsiz yol | Açık rota | Belirsiz yoldan geçen açık rota | Ort. uzama | Adres erişimi |
|---|---|---|---|---|---|---|---|
| Model işaretleri | S0 | 54 / 275 | 0 | %63,7 | 0 / 637 | 139 m | %52,7 |
| Model işaretleri | S1-15 | 31 / 275 | 0 | %77,1 | 0 / 771 | 96 m | %66,2 |
| Model işaretleri | S7 | 20 / 275 | 11 | %80,7 | 142 / 807 | 77 m | %73,6 |
| BRIGHT gerçek yıkık | S0 | 129 / 275 | 0 | %7,6 | 0 / 76 | 39 m | %4,1 |
| BRIGHT gerçek yıkık | S1-15 | 110 / 275 | 0 | %15,6 | 0 / 156 | 39 m | %9,1 |
| BRIGHT gerçek yıkık | S7 | 70 / 275 | 40 | %63,9 | 520 / 639 | 28 m | %41,3 |
