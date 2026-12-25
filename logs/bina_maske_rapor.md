# Adim 6 bina maskesi tablolari (otomatik; scripts/bina_maske_rapor.py)

## Harita ile BRIGHT karsilastirmasi

BRIGHT binasi (alaninin yarisi Maxar'da): toplam 4365, saglam 4092, hasarli 193, enkaz 80.

| harita | BRIGHT binasi var (pay 0) | var (pay 3 m) | ENKAZ binasi var (pay 0) | enkaz var (pay 3 m) | hasarli var (pay 0) | bina merkezi uzakligi m (medyan / ort.) | karo kaymasi m (medyan / ort.) | harita pikselinin BRIGHT bina disi payi |
|---|---|---|---|---|---|---|---|---|
| osm_20230205 | %0,5 | %0,5 | %0,0 | %0,0 | %1,0 | 4,61 / 7,84 | 15 karo; 3,97 / 4,08 | %12,6 |
| osm_20230220 | %72,1 | %80,7 | %23,8 | %30,0 | %64,2 | 4,20 / 5,30 | 106 karo; 3,67 / 3,26 | %24,9 |
| osm_bugun | %69,8 | %78,3 | %20,0 | %23,8 | %53,4 | 4,18 / 5,26 | 106 karo; 3,67 / 3,25 | %25,4 |
| ms | %70,4 | %80,6 | %77,5 | %86,2 | %81,3 | 4,32 / 5,90 | 105 karo; 3,37 / 3,17 | %25,9 | 

Bugunku OSM'den silinme: 2023-02-20 haritasinda olan (ortusme >= %30) BRIGHT binalari bugun yok mu?

| BRIGHT sinifi | 2023-02-20'de var | bugun geometri olarak yok | eslesen OSM kimligi bugun yok |
|---|---|---|---|
| enkaz | 19 | 3 (%15,8) | 3 (%15,8) |
| hasarli | 124 | 21 (%16,9) | 22 (%17,7) |
| saglam | 3006 | 85 (%2,8) | 87 (%2,9) | 

## Piksel Dice / P / R @0,5 ve bina duzeyi P / R @0,5

Hucre: piksel Dice (P/R) | bina P/R.

| maske_pay(m) | post_best | bright_post_seed1 | bright_post_uzun_seed2 | bright_post_seed3 |
|---|---|---|---|---|
| maskesiz | 0,068 (0,04/0,45) | b 0,49/0,41 | 0,157 (0,11/0,28) | b 0,61/0,14 | 0,136 (0,09/0,33) | b 0,61/0,24 | 0,119 (0,08/0,28) | b 0,80/0,20 |
| osm_20230205_0 | 0,000 (0,00/0,00) | b 0,00/0,00 | 0,000 (0,00/0,00) | b 0,00/0,00 | 0,000 (0,00/0,00) | b 0,00/0,00 | 0,000 (0,00/0,00) | b 0,00/0,00 |
| osm_20230205_3 | 0,000 (0,00/0,00) | b 0,00/0,00 | 0,000 (0,00/0,00) | b 0,00/0,00 | 0,000 (0,00/0,00) | b 0,00/0,00 | 0,000 (0,00/0,00) | b 0,00/0,00 |
| osm_20230205_5 | 0,000 (0,00/0,00) | b 0,00/0,00 | 0,000 (0,00/0,00) | b 0,00/0,00 | 0,000 (0,00/0,00) | b 0,00/0,00 | 0,000 (0,00/0,00) | b 0,00/0,00 |
| osm_20230220_0 | 0,041 (0,10/0,03) | b 0,20/0,01 | 0,028 (0,12/0,02) | b 0,00/0,00 | 0,032 (0,11/0,02) | b 0,00/0,00 | 0,017 (0,10/0,01) | b 0,00/0,00 |
| osm_20230220_3 | 0,060 (0,09/0,05) | b 0,07/0,01 | 0,048 (0,14/0,03) | b 0,00/0,00 | 0,052 (0,12/0,03) | b 0,12/0,01 | 0,032 (0,13/0,02) | b 0,00/0,00 |
| osm_20230220_5 | 0,071 (0,08/0,06) | b 0,16/0,04 | 0,059 (0,14/0,04) | b 0,00/0,00 | 0,064 (0,13/0,04) | b 0,11/0,01 | 0,044 (0,14/0,03) | b 0,25/0,01 |
| osm_bugun_0 | 0,036 (0,09/0,02) | b 0,20/0,01 | 0,025 (0,13/0,01) | b 0,00/0,00 | 0,025 (0,09/0,01) | b 0,00/0,00 | 0,016 (0,10/0,01) | b 0,00/0,00 |
| osm_bugun_3 | 0,048 (0,07/0,04) | b 0,07/0,01 | 0,038 (0,12/0,02) | b 0,00/0,00 | 0,039 (0,10/0,02) | b 0,12/0,01 | 0,028 (0,11/0,02) | b 0,00/0,00 |
| osm_bugun_5 | 0,056 (0,07/0,05) | b 0,11/0,03 | 0,046 (0,12/0,03) | b 0,00/0,00 | 0,048 (0,10/0,03) | b 0,11/0,01 | 0,037 (0,12/0,02) | b 0,25/0,01 |
| ms_0 | 0,359 (0,45/0,30) | b 0,80/0,15 | 0,272 (0,52/0,18) | b 0,62/0,06 | 0,308 (0,50/0,22) | b 0,80/0,10 | 0,270 (0,55/0,18) | b 0,88/0,09 |
| ms_3 | 0,369 (0,36/0,38) | b 0,76/0,31 | 0,308 (0,46/0,23) | b 0,64/0,11 | 0,344 (0,44/0,28) | b 0,70/0,20 | 0,314 (0,50/0,23) | b 0,73/0,14 |
| ms_5 | 0,351 (0,31/0,41) | b 0,72/0,36 | 0,314 (0,42/0,25) | b 0,60/0,11 | 0,348 (0,41/0,30) | b 0,64/0,20 | 0,324 (0,46/0,25) | b 0,76/0,16 |
| bright_0 | 0,507 (0,58/0,45) | b 0,49/0,41 | 0,403 (0,69/0,28) | b 0,61/0,14 | 0,448 (0,68/0,33) | b 0,61/0,24 | 0,409 (0,77/0,28) | b 0,80/0,20 |
| bright_3 | 0,401 (0,36/0,45) | b 0,49/0,41 | 0,360 (0,49/0,28) | b 0,61/0,14 | 0,397 (0,49/0,33) | b 0,61/0,24 | 0,367 (0,54/0,28) | b 0,80/0,20 |
| bright_5 | 0,363 (0,30/0,45) | b 0,49/0,41 | 0,342 (0,43/0,28) | b 0,61/0,14 | 0,378 (0,44/0,33) | b 0,61/0,24 | 0,352 (0,48/0,28) | b 0,80/0,20 | 

## Sahne disi secim

Sahneler: 1040010082698700, 1040010083278E00, 1050050044DE7E00

| model | harita secenekleri | sahne disi Dice ort. | secim 8700: secilen → diger iki sahne | secim 8E00: secilen → diger iki sahne | secim 7E00: secilen → diger iki sahne |
|---|---|---|---|---|---|
| post_best | maskesiz | 0,118 | maskesiz @0,95 → 0,120 (P 0,14 / R 0,11; bina P 1,00 / R 0,02) | maskesiz @0,90 → 0,100 (P 0,06 / R 0,24; bina P 1,00 / R 0,13) | maskesiz @0,95 → 0,134 (P 0,10 / R 0,22; bina P 1,00 / R 0,07) |
| post_best | osm_20230205 | 0,000 | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) |
| post_best | osm_20230220 | 0,061 | osm_20230220_5 @0,45 → 0,071 (P 0,08 / R 0,06; bina P 0,12 / R 0,02) | osm_20230220_5 @0,70 → 0,052 (P 0,11 / R 0,03; bina P 0,00 / R 0,00) | osm_20230220_5 @0,15 → 0,062 (P 0,04 / R 0,11; bina P 0,09 / R 0,19) |
| post_best | osm_bugun | 0,050 | osm_bugun_5 @0,40 → 0,071 (P 0,07 / R 0,07; bina P 0,14 / R 0,05) | osm_bugun_5 @0,70 → 0,030 (P 0,07 / R 0,02; bina P 0,00 / R 0,00) | osm_bugun_5 @0,15 → 0,049 (P 0,03 / R 0,08; bina P 0,06 / R 0,12) |
| post_best | ms | 0,334 | ms_3 @0,65 → 0,312 (P 0,45 / R 0,24; bina P 0,56 / R 0,12) | ms_5 @0,75 → 0,355 (P 0,43 / R 0,30; bina P 0,90 / R 0,15) | ms_0 @0,20 → 0,335 (P 0,29 / R 0,39; bina P 0,53 / R 0,56) |
| post_best | BRIGHT disi 4 harita | 0,334 | ms_3 @0,65 → 0,312 (P 0,45 / R 0,24; bina P 0,56 / R 0,12) | ms_5 @0,75 → 0,355 (P 0,43 / R 0,30; bina P 0,90 / R 0,15) | ms_0 @0,20 → 0,335 (P 0,29 / R 0,39; bina P 0,53 / R 0,56) |
| post_best | bright (tavan) | 0,475 | bright_0 @0,50 → 0,442 (P 0,56 / R 0,36; bina P 0,46 / R 0,32) | bright_0 @0,55 → 0,512 (P 0,62 / R 0,44; bina P 0,56 / R 0,37) | bright_0 @0,20 → 0,472 (P 0,38 / R 0,61; bina P 0,25 / R 0,75) |
| bright_post_seed1 | maskesiz | 0,143 | maskesiz @0,25 → 0,152 (P 0,09 / R 0,40; bina P 0,59 / R 0,41) | maskesiz @0,65 → 0,146 (P 0,11 / R 0,23; bina P 0,86 / R 0,10) | maskesiz @0,90 → 0,132 (P 0,17 / R 0,11; bina P 1,00 / R 0,02) |
| bright_post_seed1 | osm_20230205 | 0,000 | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) |
| bright_post_seed1 | osm_20230220 | 0,073 | osm_20230220_5 @0,10 → 0,098 (P 0,17 / R 0,07; bina P 0,29 / R 0,12) | osm_20230220_5 @0,10 → 0,063 (P 0,12 / R 0,04; bina P 0,19 / R 0,08) | osm_20230220_5 @0,10 → 0,056 (P 0,09 / R 0,04; bina P 0,13 / R 0,07) |
| bright_post_seed1 | osm_bugun | 0,061 | osm_bugun_5 @0,10 → 0,098 (P 0,17 / R 0,07; bina P 0,29 / R 0,12) | osm_bugun_5 @0,10 → 0,046 (P 0,10 / R 0,03; bina P 0,12 / R 0,05) | osm_bugun_5 @0,10 → 0,038 (P 0,06 / R 0,03; bina P 0,07 / R 0,03) |
| bright_post_seed1 | ms | 0,350 | ms_3 @0,10 → 0,401 (P 0,47 / R 0,35; bina P 0,52 / R 0,41) | ms_3 @0,10 → 0,339 (P 0,43 / R 0,28; bina P 0,55 / R 0,40) | ms_5 @0,10 → 0,311 (P 0,32 / R 0,30; bina P 0,52 / R 0,53) |
| bright_post_seed1 | BRIGHT disi 4 harita | 0,350 | ms_3 @0,10 → 0,401 (P 0,47 / R 0,35; bina P 0,52 / R 0,41) | ms_3 @0,10 → 0,339 (P 0,43 / R 0,28; bina P 0,55 / R 0,40) | ms_5 @0,10 → 0,311 (P 0,32 / R 0,30; bina P 0,52 / R 0,53) |
| bright_post_seed1 | bright (tavan) | 0,469 | bright_0 @0,10 → 0,544 (P 0,74 / R 0,43; bina P 0,50 / R 0,49) | bright_0 @0,10 → 0,437 (P 0,65 / R 0,33; bina P 0,47 / R 0,47) | bright_0 @0,10 → 0,426 (P 0,58 / R 0,34; bina P 0,50 / R 0,58) |
| bright_post_uzun_seed2 | maskesiz | 0,160 | maskesiz @0,75 → 0,160 (P 0,10 / R 0,37; bina P 0,78 / R 0,17) | maskesiz @0,80 → 0,142 (P 0,10 / R 0,23; bina P 0,86 / R 0,10) | maskesiz @0,90 → 0,176 (P 0,21 / R 0,15; bina P 1,00 / R 0,05) |
| bright_post_uzun_seed2 | osm_20230205 | 0,000 | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) |
| bright_post_uzun_seed2 | osm_20230220 | 0,069 | osm_20230220_5 @0,10 → 0,089 (P 0,10 / R 0,08; bina P 0,16 / R 0,12) | osm_20230220_5 @0,10 → 0,067 (P 0,10 / R 0,05; bina P 0,15 / R 0,08) | osm_20230220_5 @0,35 → 0,052 (P 0,10 / R 0,04; bina P 0,17 / R 0,03) |
| bright_post_uzun_seed2 | osm_bugun | 0,055 | osm_bugun_5 @0,10 → 0,089 (P 0,10 / R 0,08; bina P 0,16 / R 0,12) | osm_bugun_5 @0,10 → 0,046 (P 0,08 / R 0,03; bina P 0,10 / R 0,05) | osm_bugun_5 @0,35 → 0,029 (P 0,06 / R 0,02; bina P 0,09 / R 0,02) |
| bright_post_uzun_seed2 | ms | 0,339 | ms_3 @0,10 → 0,377 (P 0,36 / R 0,39; bina P 0,39 / R 0,41) | ms_5 @0,70 → 0,328 (P 0,48 / R 0,25; bina P 0,88 / R 0,12) | ms_5 @0,65 → 0,313 (P 0,40 / R 0,26; bina P 0,70 / R 0,12) |
| bright_post_uzun_seed2 | BRIGHT disi 4 harita | 0,339 | ms_3 @0,10 → 0,377 (P 0,36 / R 0,39; bina P 0,39 / R 0,41) | ms_5 @0,70 → 0,328 (P 0,48 / R 0,25; bina P 0,88 / R 0,12) | ms_5 @0,65 → 0,313 (P 0,40 / R 0,26; bina P 0,70 / R 0,12) |
| bright_post_uzun_seed2 | bright (tavan) | 0,489 | bright_0 @0,10 → 0,539 (P 0,60 / R 0,49; bina P 0,37 / R 0,51) | bright_0 @0,10 → 0,470 (P 0,62 / R 0,38; bina P 0,42 / R 0,47) | bright_0 @0,15 → 0,458 (P 0,61 / R 0,36; bina P 0,54 / R 0,56) |
| bright_post_seed3 | maskesiz | 0,120 | maskesiz @0,55 → 0,140 (P 0,09 / R 0,39; bina P 0,69 / R 0,22) | maskesiz @0,70 → 0,106 (P 0,07 / R 0,22; bina P 0,86 / R 0,10) | maskesiz @0,95 → 0,113 (P 0,15 / R 0,09; bina P 1,00 / R 0,02) |
| bright_post_seed3 | osm_20230205 | 0,000 | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) | osm_20230205_0 @0,10 → 0,000 (P 0,00 / R 0,00; bina P 0,00 / R 0,00) |
| bright_post_seed3 | osm_20230220 | 0,056 | osm_20230220_5 @0,10 → 0,084 (P 0,13 / R 0,06; bina P 0,25 / R 0,10) | osm_20230220_5 @0,10 → 0,054 (P 0,12 / R 0,03; bina P 0,25 / R 0,07) | osm_20230220_5 @0,10 → 0,031 (P 0,07 / R 0,02; bina P 0,14 / R 0,03) |
| bright_post_seed3 | osm_bugun | 0,050 | osm_bugun_5 @0,10 → 0,084 (P 0,13 / R 0,06; bina P 0,25 / R 0,10) | osm_bugun_5 @0,10 → 0,045 (P 0,11 / R 0,03; bina P 0,21 / R 0,05) | osm_bugun_5 @0,10 → 0,020 (P 0,05 / R 0,01; bina P 0,08 / R 0,02) |
| bright_post_seed3 | ms | 0,338 | ms_5 @0,10 → 0,402 (P 0,42 / R 0,39; bina P 0,51 / R 0,44) | ms_5 @0,15 → 0,331 (P 0,44 / R 0,26; bina P 0,69 / R 0,33) | ms_5 @0,45 → 0,282 (P 0,40 / R 0,22; bina P 0,77 / R 0,17) |
| bright_post_seed3 | BRIGHT disi 4 harita | 0,338 | ms_5 @0,10 → 0,402 (P 0,42 / R 0,39; bina P 0,51 / R 0,44) | ms_5 @0,15 → 0,331 (P 0,44 / R 0,26; bina P 0,69 / R 0,33) | ms_5 @0,45 → 0,282 (P 0,40 / R 0,22; bina P 0,77 / R 0,17) |
| bright_post_seed3 | bright (tavan) | 0,459 | bright_0 @0,10 → 0,547 (P 0,72 / R 0,44; bina P 0,44 / R 0,44) | bright_0 @0,10 → 0,427 (P 0,71 / R 0,31; bina P 0,49 / R 0,40) | bright_0 @0,10 → 0,404 (P 0,66 / R 0,29; bina P 0,54 / R 0,44) | 

### OLCUT (model + harita + pay + esik secim sahnesinde)

- secim 1040010082698700: post_best / ms_3 @0,65 (secim sahnesi Dice 0,407) → diger iki sahne Dice 0,312 (P 0,449 / R 0,240); bina P 0,556 / R 0,122 / F1 0,200
- secim 1040010083278E00: bright_post_uzun_seed2 / ms_5 @0,70 (secim sahnesi Dice 0,372) → diger iki sahne Dice 0,328 (P 0,477 / R 0,250); bina P 0,875 / R 0,117 / F1 0,206
- secim 1050050044DE7E00: bright_post_seed3 / ms_5 @0,45 (secim sahnesi Dice 0,437) → diger iki sahne Dice 0,282 (P 0,402 / R 0,217); bina P 0,769 / R 0,169 / F1 0,278

**Sahne disi Dice ortalamasi: 0,308 → MASKE YETERLI**

Ayni secim BRIGHT maskesiyle (tavan): 0,438

