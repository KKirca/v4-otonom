# Adim 6 teshis tablolari (otomatik; scripts/teshis_rapor.py)

## Islahiye sahneleri

| sahne (catalog_id) | tarih | bakis acisi (off-nadir, °) | karo | enkazli karo | gecerli piksellerde enkaz |
|---|---|---|---|---|---|
| 1040010082698700 | 2023-02-07 | 6,0–6,0 | 55 | 14 | %0,446 |
| 1050050044DE7E00 | 2023-02-07 | 23,1–23,1 | 38 | 11 | %0,332 |
| 1040010083278E00 | 2023-02-13 | 27,8–28,3 | 32 | 9 | %0,249 | 

## 1) Esik taramasi (0,10–0,95, adim 0,05)

Tam tarama: outputs/teshis/esik_taramasi.csv. 'sahne disi' satirinda esik bir sahnede secilip diger iki sahnede olculur. **iyimser** = esik ayni veride secilip olculdu.

| model | Isl. Dice @0,5 | P @0,5 | R @0,5 | sahne disi Dice (secilen sahne→esik) | sahne disi Dice (secilen sahne→esik) | sahne disi Dice (secilen sahne→esik) | Isl. en iyi (**iyimser**) | KATE val Dice @0,5 | KATE, Isl. esigiyle | KATE en iyi (**iyimser**) |
|---|---|---|---|---|---|---|---|---|---|---|
| post_best | 0,068 | 0,037 | 0,454 | 0,120 (…8700→0,95) | 0,134 (…7E00→0,95) | 0,100 (…8E00→0,90) | 0,123 @ 0,95 (P 0,094 / R 0,177) | 0,543 | 0,167 @ 0,95 | 0,568 @ 0,35 |
| bright_post_seed1 | 0,157 | 0,108 | 0,285 | 0,152 (…8700→0,25) | 0,132 (…7E00→0,90) | 0,146 (…8E00→0,65) | 0,165 @ 0,80 (P 0,145 / R 0,192) | 0,472 | 0,490 @ 0,80 | 0,490 @ 0,75 |
| bright_post_seed2 | 0,057 | 0,032 | 0,265 | 0,066 (…8700→0,70) | 0,079 (…7E00→0,90) | 0,051 (…8E00→0,90) | 0,070 @ 0,85 (P 0,047 / R 0,138) | 0,485 | 0,413 @ 0,85 | 0,486 @ 0,40 |
| bright_post_seed3 | 0,119 | 0,076 | 0,278 | 0,140 (…8700→0,55) | 0,113 (…7E00→0,95) | 0,106 (…8E00→0,70) | 0,140 @ 0,90 (P 0,122 / R 0,165) | 0,508 | 0,430 @ 0,90 | 0,508 @ 0,50 |
| bright_post_uzun_seed2 | 0,136 | 0,085 | 0,334 | 0,160 (…8700→0,75) | 0,176 (…7E00→0,90) | 0,142 (…8E00→0,80) | 0,182 @ 0,90 (P 0,181 / R 0,182) | 0,505 | 0,453 @ 0,90 | 0,509 @ 0,65 |
| d1_xbd_zero_shot | 0,382 | 0,786 | 0,252 | 0,404 (…8700→0,25) | 0,466 (…7E00→0,30) | 0,247 (…8E00→0,60) | 0,445 @ 0,30 (P 0,482 / R 0,414) | – | – | – | 

Sahne basina Dice @0,5 (P / R):

| model | …8700 (6,0°) | …7E00 (23,1°) | …8E00 (27,9°) |
|---|---|---|---|
| post_best | 0,065 (P 0,035 / R 0,530) | 0,053 (P 0,029 / R 0,326) | 0,132 (P 0,078 / R 0,422) |
| bright_post_seed1 | 0,144 (P 0,108 / R 0,214) | 0,138 (P 0,086 / R 0,358) | 0,244 (P 0,179 / R 0,386) |
| bright_post_seed2 | 0,059 (P 0,035 / R 0,189) | 0,041 (P 0,022 / R 0,358) | 0,123 (P 0,074 / R 0,351) |
| bright_post_seed3 | 0,096 (P 0,065 / R 0,182) | 0,102 (P 0,059 / R 0,392) | 0,302 (P 0,247 / R 0,390) |
| bright_post_uzun_seed2 | 0,146 (P 0,102 / R 0,260) | 0,093 (P 0,052 / R 0,405) | 0,281 (P 0,205 / R 0,449) |
| d1_xbd_zero_shot | 0,329 (P 0,834 / R 0,205) | 0,330 (P 0,826 / R 0,206) | 0,565 (P 0,708 / R 0,470) | 

## 2) Yanlis alarmlarin dagilimi (esik 0,5)

Yanlis alarm = etiketi 0 (bina disi) ya da 1 (saglam) olup p > 0,5 olan piksel. Hasarli (2) bina piksellerinde tahmin Dice'a girmez, ayrica gosterilir (yanlis alarm sayisina eklenmez).

| model | yanlis alarm px | bina disi payi | saglam bina payi | hasarli binada tahmin px | bina disi px'in isaretlenen orani | saglam px'in isaretlenen orani | hasarli px'in isaretlenen orani | enkaz px'in bulunan orani (recall) |
|---|---|---|---|---|---|---|---|---|
| post_best | 5,521,737 | %97,2 | %2,8 | 65,265 | %4,67 | %1,20 | %6,65 | %45,4 |
| bright_post_seed1 | 1,083,855 | %94,5 | %5,5 | 45,076 | %0,89 | %0,46 | %4,59 | %28,5 |
| bright_post_seed2 | 3,745,759 | %98,4 | %1,6 | 27,535 | %3,20 | %0,47 | %2,81 | %26,5 |
| bright_post_seed3 | 1,568,722 | %97,6 | %2,4 | 37,232 | %1,33 | %0,29 | %3,79 | %27,8 |
| bright_post_uzun_seed2 | 1,666,353 | %95,7 | %4,3 | 43,762 | %1,39 | %0,56 | %4,46 | %33,4 |
| d1_xbd_zero_shot | 31,771 | %67,0 | %33,0 | 31,783 | %0,02 | %0,08 | %3,24 | %25,2 | 

Sahneye (ve bakis acisina) gore yanlis alarm, esik 0,5 (px/km²: kapsanan alana gore yanlis alarm pikseli; alan 0,3052 m piksel boyuyla):

| model | …8700 (6,0°) | …7E00 (23,1°) | …8E00 (27,9°) |
|---|---|---|---|
| post_best | 3,707,728 px; 699,285 /km² bina disi %97 | 1,406,144 px; 384,751 /km² bina disi %98 | 407,865 px; 131,623 /km² bina disi %92 |
| bright_post_seed1 | 444,435 px; 83,821 /km² bina disi %91 | 493,675 px; 135,080 /km² bina disi %99 | 145,745 px; 47,034 /km² bina disi %90 |
| bright_post_seed2 | 1,321,310 px; 249,202 /km² bina disi %98 | 2,064,268 px; 564,828 /km² bina disi %99 | 360,181 px; 116,235 /km² bina disi %96 |
| bright_post_seed3 | 659,375 px; 124,359 /km² bina disi %97 | 811,584 px; 222,067 /km² bina disi %99 | 97,763 px; 31,549 /km² bina disi %86 |
| bright_post_uzun_seed2 | 577,350 px; 108,889 /km² bina disi %94 | 945,599 px; 258,736 /km² bina disi %98 | 143,404 px; 46,278 /km² bina disi %87 |
| d1_xbd_zero_shot | 10,248 px; 1,933 /km² bina disi %74 | 5,590 px; 1,530 /km² bina disi %64 | 15,933 px; 5,142 /km² bina disi %64 | 

## 3) BRIGHT bina sinirlariyla maskeleme (UST SINIR) ve bina duzeyi

Tahmin BRIGHT bina maskesinin disinda sifirlanir. Gercek kullanimda bu sinirlar yok; OSM binalari gerekir. Bina = etiket>0 bileseni (4-komsu), sinif = cogunluk; bina 'enkaz' denir eger kapsanan piksellerinde ortalama p > esik. Alaninin yarisindan azi Maxar goruntusunde olan binalar cikarildi.

Bina sayisi: toplam 4448, kapsamasi yeterli 4365 (saglam 4092, hasarli 193, enkaz 80).

| model | maskeli piksel Dice @0,5 | maskeli en iyi (**iyimser**) | bina P / R / F1 @0,5 | bina TP/FP/hasarli→enkaz @0,5 | bina F1 sahne disi (secilen sahne→esik) | bina F1 sahne disi (secilen sahne→esik) | bina F1 sahne disi (secilen sahne→esik) | bina en iyi F1 (**iyimser**) |
|---|---|---|---|---|---|---|---|---|
| post_best | 0,507 | 0,509 @ 0,45 | 0,493 / 0,412 / 0,449 | 33/34/7 | 0,389 (…8700→0,45) | 0,482 (…7E00→0,40) | 0,492 (…8E00→0,45) | 0,475 @ 0,45 (P 0,475 / R 0,475) |
| bright_post_seed1 | 0,403 | 0,458 @ 0,10 | 0,611 / 0,138 / 0,224 | 11/7/5 | 0,494 (…8700→0,10) | 0,442 (…7E00→0,30) | 0,467 (…8E00→0,10) | 0,500 @ 0,10 (P 0,488 / R 0,512) |
| bright_post_seed2 | 0,379 | 0,433 @ 0,10 | 0,538 / 0,175 / 0,264 | 14/12/1 | 0,367 (…8700→0,10) | 0,366 (…7E00→0,30) | 0,392 (…8E00→0,10) | 0,428 @ 0,15 (P 0,430 / R 0,425) |
| bright_post_seed3 | 0,409 | 0,449 @ 0,10 | 0,800 / 0,200 / 0,320 | 16/4/3 | 0,474 (…8700→0,15) | 0,442 (…7E00→0,30) | 0,257 (…8E00→0,45) | 0,478 @ 0,15 (P 0,569 / R 0,412) |
| bright_post_uzun_seed2 | 0,448 | 0,486 @ 0,10 | 0,613 / 0,237 / 0,342 | 19/12/4 | 0,460 (…8700→0,15) | 0,539 (…7E00→0,20) | 0,486 (…8E00→0,15) | 0,503 @ 0,20 (P 0,535 / R 0,475) |
| d1_xbd_zero_shot | 0,396 | 0,563 @ 0,15 | 0,773 / 0,212 / 0,333 | 17/5/4 | 0,430 (…8700→0,20) | 0,449 (…7E00→0,15) | 0,267 (…8E00→0,45) | 0,478 @ 0,20 (P 0,423 / R 0,550) | 

