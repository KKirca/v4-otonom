# Taze sınama: 181 yol parçası

Yöntem ve seçim kuralı ölçümden önce yazıldı (docs/YOL_KAPATMA.md, Bölüm 8). Betik: `scripts/yol_taze.py`.

## Etiketle karşılaştırma, yapay zekâ (geçici) (BRIGHT yıkık binalarıyla)

Etiketler: 79 açık, 36 kısmen, 19 kapalı, 47 kararsız (karşılaştırmaya girmez).

| Seçenek | Kapalıyı kapattı | Kapalıya yalnız belirsiz dedi | Uyarısız kapalı | Kısmeni kapattı / belirsiz | Açığı yanlış kapattı | Açığa belirsiz dedi |
|---|---|---|---|---|---|---|
| S0 | 19 / 19 | 0 | 0 | 35 / 0 (36) | 61 / 79 | 0 |
| S1-10 | 17 / 19 | 0 | 2 | 27 / 0 (36) | 15 / 79 | 0 |
| S1-15 | 19 / 19 | 0 | 0 | 32 / 0 (36) | 34 / 79 | 0 |
| S3 | 17 / 19 | 0 | 2 | 26 / 0 (36) | 15 / 79 | 0 |
| S7 | 17 / 19 | 2 | 0 | 26 / 6 (36) | 15 / 79 | 19 |

**Önceden yazılan kuralın seçtiği: S7** (geçici; son karar Kuzey'in kontrolünden sonra)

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
