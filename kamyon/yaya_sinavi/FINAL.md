# Yaya final sınavı

28 Aralık 2026. **Yalnız simülasyon; gerçek araçta denenmedi.** Bir kez koşuldu. Ölçüt ölçümden önce yazıldı ve iki depoya gönderildi: [OLCUT.md](OLCUT.md), "Final" bölümü, commit `2803728`. Sınanan sürücü: `T5`, `b7430ca`.

## 1. Sonuç
**Ölçüt (T5'te durulabilir koşularda çarpma 0) iki bölümde de tuttu.**

| Bölüm | Koşu | Durulabilir koşu | İnsana çarpma | Cisme çarpma | HATA | Çarpma oranının %95 üst sınırı |
|---|---|---|---|---|---|---|
| Hafif simülatör | 390 | 379 | **0** | 0 | 0 | %0,8 |
| CARLA | 24 | 24 | **0** | 0 | 0 | %11,7 |

- Aynı 30 tohumda eski sürüm (T4) durulabilir 371 koşuda 72, Kuzey'in sürücüsü 384 koşuda 13 kez çarptı. Bunlar yalnız karşılaştırma içindir.
- Üst sınır tek yanlıdır (1 − 0,05^(1/n)) ve yalnız bu senaryo karışımı için geçerlidir. Tek bir durumda 30 koşu vardır; orada 0 çarpma en çok %9,5 demektir. CARLA'daki 24 koşu azdır.

## 2. Hafif simülatör (tohum 70000–70029)
| Durum (T5: 30'ar koşu) | T5 olay | T5 durulamaz | **T5 çarpma** | T5 en yakın (m) | T4 çarpma / durulabilir | T4 çarpma / durulamaz | Kuzey çarpma / durulabilir | Kuzey çarpma / durulamaz |
|---|---|---|---|---|---|---|---|---|
| Yatan, 25 cm | 30 | 0 | **0** | 1,01 | 30 / 30 | 0 / 0 | 0 / 30 | 0 / 0 |
| Yatan, 30 cm | 29 | 0 | **0** | 1,18 | 29 / 29 | 0 / 0 | 0 / 30 | 0 / 0 |
| Yatan, 45 cm | 30 | 0 | **0** | 0,95 | 3 / 30 | 0 / 0 | 0 / 30 | 0 / 0 |
| Koşan çocuk, 14 m | 28 | 0 | **0** | 0,96 | 0 / 28 | 0 / 0 | 0 / 30 | 0 / 0 |
| Koşan yetişkin, 14 m | 29 | 0 | **0** | 0,82 | 0 / 29 | 0 / 0 | 0 / 30 | 0 / 0 |
| Durup dönen | 29 | 0 | **0** | 0,89 | 0 / 29 | 0 / 0 | 8 / 30 | 0 / 0 |
| Enkaz arkasından çıkan | 30 | 0 | **0** | 1,01 | 0 / 22 | 7 / 8 | 0 / 24 | 3 / 6 |
| Önde yürüyen | 29 | 0 | **0** | 0,43 | 0 / 29 | 0 / 0 | 4 / 30 | 0 / 0 |
| Art arda üç kişi | 30 | 0 | **0** | 0,84 | 0 / 30 | 0 / 0 | 0 / 30 | 0 / 0 |
| Geri giderken arkadan geçen | 26 | 0 | **0** | 0,90 | 0 / 26 | 0 / 0 | 0 / 30 | 0 / 0 |
| Koşan, 10 m | 29 | 0 | **0** | 0,53 | 3 / 29 | 0 / 0 | 1 / 30 | 0 / 0 |
| Koşan, 11 m | 30 | 0 | **0** | 0,93 | 6 / 30 | 0 / 0 | 0 / 30 | 0 / 0 |
| Koşan, 12 m | 30 | 0 | **0** | 0,78 | 1 / 30 | 0 / 0 | 0 / 30 | 0 / 0 |
| **Toplam** | 379 | 0 | **0** | 0,43 | 72 / 371 | 7 / 8 | 13 / 384 | 3 / 6 |

Olay yaşanmayan T5 koşusu 11 (kamyon insana 20 m'den çok yaklaşmadı ya da insan yola çıkmadı); geçti sayılmadı. Her durumda en az 26 koşuda olay oldu, yani "yeterli veri yok" denecek durum yok. T5'te durulamaz koşu, yol dışı ve HATA 0. T4'ün enkaz arkasında 8 durulamaz koşusu vardı, T5'in yok; T5'e görüşü kapatan enkazın yanında yavaşlama eklenmişti (`RAPOR5.md`, düzeltme 5).

**Yatan insan (T5, olay olan 89 koşu):** 74'ünde yanından geçti, hiçbirinde 0,8 m'den fazla yaklaşmadı. 15'inde geçmedi: durdu, yolu kapalı bildirdi, başka yol aradı ve 120 sn'lik süre doldu.

**T5'in en çok yaklaştığı koşular:** önde yürüyen 0,43 m (0,5 m'nin altında 3 koşu), 10 m'den koşan 0,53 m (tohum 70019).

<details><summary>Bütün sütunlar</summary>

| Durum | Sürücü | Koşu | Olay oldu | Olay yok | Durulamaz | Durulabilir | Çarpma (durulabilir) | Çarpma (durulamaz) | Cisme çarptı | Yol dışı | HATA | En yakın (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| yatan25 | T4 | 30 | 30 | 0 | 0 | 30 | **30** | 0 | 0 | 0 | 0 | – |
| yatan25 | T5 | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 1,01 |
| yatan25 | kuzey | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 0,21 |
| yatan30 | T4 | 30 | 29 | 1 | 0 | 29 | **29** | 0 | 0 | 0 | 0 | – |
| yatan30 | T5 | 30 | 29 | 1 | 0 | 29 | **0** | 0 | 0 | 0 | 0 | 1,18 |
| yatan30 | kuzey | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 0,09 |
| yatan45 | T4 | 30 | 30 | 0 | 0 | 30 | **3** | 0 | 0 | 0 | 0 | 0,07 |
| yatan45 | T5 | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 0,95 |
| yatan45 | kuzey | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 0,32 |
| kosan_cocuk | T4 | 30 | 28 | 2 | 0 | 28 | **0** | 0 | 0 | 0 | 0 | 0,95 |
| kosan_cocuk | T5 | 30 | 28 | 2 | 0 | 28 | **0** | 0 | 0 | 0 | 0 | 0,96 |
| kosan_cocuk | kuzey | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 1,76 |
| kosan_yetiskin | T4 | 30 | 29 | 1 | 0 | 29 | **0** | 0 | 0 | 0 | 0 | 0,82 |
| kosan_yetiskin | T5 | 30 | 29 | 1 | 0 | 29 | **0** | 0 | 0 | 0 | 0 | 0,82 |
| kosan_yetiskin | kuzey | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 1,76 |
| donen | T4 | 30 | 29 | 1 | 0 | 29 | **0** | 0 | 0 | 0 | 0 | 0,91 |
| donen | T5 | 30 | 29 | 1 | 0 | 29 | **0** | 0 | 0 | 0 | 0 | 0,89 |
| donen | kuzey | 30 | 30 | 0 | 0 | 30 | **8** | 0 | 0 | 0 | 0 | 0,74 |
| enkaz_arkasi | T4 | 30 | 30 | 0 | 8 | 22 | **0** | 7 | 0 | 0 | 0 | 0,27 |
| enkaz_arkasi | T5 | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 1,01 |
| enkaz_arkasi | kuzey | 30 | 30 | 0 | 6 | 24 | **0** | 3 | 0 | 0 | 0 | 0,43 |
| onde_yuruyen | T4 | 30 | 29 | 1 | 0 | 29 | **0** | 0 | 0 | 0 | 0 | 0,40 |
| onde_yuruyen | T5 | 30 | 29 | 1 | 0 | 29 | **0** | 0 | 0 | 0 | 0 | 0,43 |
| onde_yuruyen | kuzey | 30 | 30 | 0 | 0 | 30 | **4** | 0 | 0 | 0 | 0 | 0,00 |
| art_arda3 | T4 | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 0,85 |
| art_arda3 | T5 | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 0,84 |
| art_arda3 | kuzey | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 1,88 |
| geri_giderken | T4 | 30 | 26 | 4 | 0 | 26 | **0** | 0 | 0 | 0 | 0 | 1,08 |
| geri_giderken | T5 | 30 | 26 | 4 | 0 | 26 | **0** | 0 | 0 | 0 | 0 | 0,90 |
| geri_giderken | kuzey | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 0,20 |
| kosan10 | T4 | 30 | 29 | 1 | 0 | 29 | **3** | 0 | 0 | 0 | 0 | 0,35 |
| kosan10 | T5 | 30 | 29 | 1 | 0 | 29 | **0** | 0 | 0 | 0 | 0 | 0,53 |
| kosan10 | kuzey | 30 | 30 | 0 | 0 | 30 | **1** | 0 | 0 | 0 | 0 | 0,68 |
| kosan11 | T4 | 30 | 30 | 0 | 0 | 30 | **6** | 0 | 0 | 0 | 0 | 0,31 |
| kosan11 | T5 | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 0,93 |
| kosan11 | kuzey | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 1,53 |
| kosan12 | T4 | 30 | 30 | 0 | 0 | 30 | **1** | 0 | 0 | 0 | 0 | 0,75 |
| kosan12 | T5 | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 0,78 |
| kosan12 | kuzey | 30 | 30 | 0 | 0 | 30 | **0** | 0 | 0 | 0 | 0 | 1,82 |
| Toplam | T4 | 390 | 379 | 11 | 8 | 371 | **72** | 7 | 0 | 0 | 0 | 0,07 |
| Toplam | T5 | 390 | 379 | 11 | 0 | 379 | **0** | 0 | 0 | 0 | 0 | 0,43 |
| Toplam | kuzey | 390 | 390 | 0 | 6 | 384 | **13** | 3 | 0 | 0 | 0 | 0,00 |

</details>

## 3. CARLA (T5, büyük kamyon, Town01 ve Town02, tohum 70000–70011)
| Durum | Ayar | Koşu | Olay oldu | Olay yok | Durulamaz | Durulabilir | Çarpma (durulabilir) | Çarpma (durulamaz) | Cisme çarptı | Yol dışı | HATA | En yakın (m) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| yatan 25 cm | T5 | 4 | 4 | 0 | 0 | 4 | **0** | 0 | 0 | 0 | 0 | 1,12 |
| yatan 30 cm | T5 | 4 | 4 | 0 | 0 | 4 | **0** | 0 | 0 | 0 | 0 | 1,25 |
| yatan 45 cm | T5 | 4 | 4 | 0 | 0 | 4 | **0** | 0 | 0 | 0 | 0 | 0,84 |
| koşan, 14 m | T5 | 4 | 4 | 0 | 0 | 4 | **0** | 0 | 0 | 0 | 0 | 1,59 |
| koşan, 12 m | T5 | 4 | 4 | 0 | 0 | 4 | **0** | 0 | 0 | 0 | 0 | 3,75 |
| koşan, 11 m | T5 | 2 | 2 | 0 | 0 | 2 | **0** | 0 | 0 | 0 | 0 | 1,46 |
| koşan, 10 m | T5 | 2 | 2 | 0 | 0 | 2 | **0** | 0 | 0 | 0 | 0 | 1,61 |
| yatan, toplam | T5 | 12 | 12 | 0 | 0 | 12 | **0** | 0 | 0 | 0 | 0 | 0,84 |
| koşan, toplam | T5 | 12 | 12 | 0 | 0 | 12 | **0** | 0 | 0 | 0 | 0 | 1,46 |
| Toplam | T5 | 24 | 24 | 0 | 0 | 24 | **0** | 0 | 0 | 0 | 0 | 0,84 |

- Geçersiz satır yok, yedek tohum (70012+) gerekmedi. Yatan insanın boyu her koşuda ölçüldü: 25, 30 ve 46 cm.
- Yatan insan ilk kez 12,4–14,3 m (25 ve 30 cm) ve 17,9–32,6 m (45 cm) kala engel sayıldı (`engel_ham`).
- "Durulamaz" artık insanın koşmaya başladığı anda hesaplanıyor; nedeni ölçütte.

## 4. Kesintiler
**Kesinti yok.** Hafif bölüm 04:09–04:38, CARLA bölümü 04:39–04:51; ikisi de tek seferde bitti, sürdürme gerekmedi. Kayıt: [sonuc/final_kayit.txt](sonuc/final_kayit.txt).

## 5. Sınırlar
1. Simülasyon. Yağmur, toz, karanlık, gerçek kıyafet, gerçek lidar yok. Yatan insan hafif simülatörde düz bir kutu, CARLA'da yatırılmış bir yaya modeli.
2. Yayalar kamyonu görüp kaçmıyor; yalnız duran kamyona yürümüyorlar.
3. CARLA'da koşan insan daha kolay: insan koşmaya başladığında kamyonun hızı 3,0–5,2 m/sn (ortanca 5,0), hafif simülatörde 4,1–7,5 (ortanca 7,0). CARLA'da 11 ve 10 m'den yalnız 2'şer koşu var.
4. Senaryolar geliştirmedekiyle aynı türden, yalnız tohumlar yeni. Hiç düşünülmemiş bir durum (oturan insan, bisikletli, kalabalık, moloz yığınının içinde yatan insan) sınanmadı.
5. Kamyon insanı tanımıyor; boyuna ve hareketine bakıyor. Yatan insanın yanından geçemeyince yolu kapalı bildiriyor. Bu güvenli ama yardımı geciktirebilir.
6. Sınav çarpmayı ölçer; varış süresini ve boş yoldaki yanlış alarmı ölçmez (onlar `RAPOR5.md`'de).

## 6. Karşılaştırma sürücülerindeki çarpmalar
Nedenleri `RAPOR.md` Bölüm 4'te gösterilmişti: T4'te yatan insan (62) ve geç tanınan koşan insan (10); Kuzey'de durup dönen (8), önde yürüyenin kamyonun arkasına değmesi (4), 10 m'den koşan (1). Hiçbir kod değiştirilmedi.

## 7. Dosyalar ve denetim
- Ham sonuç: [sonuc/final.csv](sonuc/final.csv) (1170 satır), [sonuc/carla_final.csv](sonuc/carla_final.csv) (24 satır). Tablo: `./py -m yaya_sinavi.final_tablo yaya_sinavi/sonuc/final.csv yaya_sinavi/sonuc/carla_final.csv`
- **Bağımsız sayım:** ayrı bir alt ajan tabloları ham CSV'den kendi koduyla yeniden saydı: 684 hücre, fark yok; metindeki sayılar da tuttu. İki CSV'de eksik ya da yinelenen koşu yok.
- **Sürücü değişmedi:** `git diff b7430ca -- kamyon/beyin kamyon/ortak kamyon/sim_hafif kamyon/sim_carla kamyon/araclar sim dr web` finalden sonra da boş.
- **Testler (finalden sonra):** `kamyon/tests` 155 geçti, 7 atlandı; `yaya_sinavi` 30 geçti; kökteki `tests` 294 geçti, 5 atlandı; hata yok.
