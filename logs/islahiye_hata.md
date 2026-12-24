# Modelin zayıf yanı: İslahiye (eğitim yok; sonuçlar yalnız aday)

Varsayılan model (tohum 1). İşaret = ortalama olasılık > 0,5; parantez içinde K-18'in kapatma eşiği (≥ 0,60).

| Grup | Yıkık bina | Bulunan | Sağlam bina | Yanlış işaretlenen |
|---|---|---|---|---|
| 0–60 m² | 7 | 2 (1), %29 | 662 | 6 (3), %0,9 |
| 60–120 m² | 11 | 5 (5), %45 | 648 | 1 (0), %0,2 |
| 120–250 m² | 26 | 7 (7), %27 | 1405 | 4 (4), %0,3 |
| 250 m² ve üstü | 37 | 23 (19), %62 | 626 | 1 (1), %0,2 |
| Sahne 1040010082698700 | 39 | 22 (19), %56 | 1385 | 4 (3), %0,3 |
| Sahne 1040010083278E00 | 19 | 9 (8), %47 | 900 | 5 (5), %0,6 |
| Sahne 1050050044DE7E00 | 23 | 6 (5), %26 | 1056 | 3 (0), %0,3 |
| Toplam | 81 | 37 (32), %46 | 3341 | 12 (8), %0,4 |

Kaçan 44 yıkığın 34 tanesinde olasılık 0,2'nin altında: model onları hiç görmüyor, eşik düşürmek yetmez.

## Tek model mi, ortalama mı?

| Yöntem | Piksel Dice / P / R | Bulunan yıkık (> 0,5) | Yanlış sağlam | Kapat (≥ 0,60): yıkık / sağlam | AP | AP farkı, %95 aralık |
|---|---|---|---|---|---|---|
| Tohum 1 (varsayılan) | 0,452 / 0,446 / 0,457 | 37 / 81 | 12 / 3341 | 32 / 8 | 0,570 | — |
| Tohum 2 | 0,438 / 0,441 / 0,434 | 35 / 81 | 11 / 3341 | 30 / 7 | 0,573 | -0,038 … 0,045 |
| Tohum 3 | 0,430 / 0,402 / 0,462 | 38 / 81 | 16 / 3341 | 34 / 12 | 0,561 | -0,064 … 0,046 |
| 3 tohum ortalaması | 0,454 / 0,461 / 0,446 | 38 / 81 | 11 / 3341 | 35 / 8 | 0,586 | -0,016 … 0,049 |
| Tohum 1, 8 yön ortalaması | 0,466 / 0,479 / 0,454 | 38 / 81 | 7 / 3341 | 31 / 3 | 0,617 | 0,004 … 0,088 |
| 3 tohum × 8 yön | 0,457 / 0,476 / 0,440 | 37 / 81 | 8 / 3341 | 31 / 3 | 0,608 | -0,001 … 0,077 |
