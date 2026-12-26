# Rapor — Deprem şehrinde otonom kamyon (26 Aralık 2026)

**Sonuç, 5 satırda**

1. Kamyon **simülasyonda** kendi kendine A'dan B'ye gidiyor, engelin yanından geçiyor, yol kapalıysa durup bildiriyor ve yeni rotayla varıyor.
2. İki simülatörde de sınavların hepsi ilk seferde geçti: sürüş 10/10, engeli geçme 10/10, kapalı yol 5/5. Hiç çarpma olmadı.
3. Kahramanmaraş'ın gerçek sokaklarında, uydu modelinin bulduğu hasarla, 5 ek engelin 5'inde de yeni rotayla vardı.
4. Uydu bilgisi 24 yolculuğun çoğunda bir şey değiştirmedi, 5'inde 1–6 dakika kazandırdı, hiçbirinde ciddi zaman kaybettirmedi.
5. En büyük eksik: kamyon yerini kusursuz biliyor varsayılıyor. Konumu 0,6 m kaydırınca 20 yolculuğun 12'sinde yoldan taştı. Gerçek araca bu hâliyle takılamaz.

## 1. Aşamalar

| Aşama | Ölçüt | Sonuç | Durum | Kanıt |
|---|---|---|---|---|
| 0 Hazırlık | Ortam kurulu, CARLA iniyor | Kuruldu; arşiv silindi | TAMAM | `ORTAM.md` |
| 1 Hafif simülatör | Testler geçiyor, düz yolda sapmıyor | Düz yolda sapma p95 < 0,15 m | TAMAM | `tests/test_temel.py` |
| 2 Sürüş (S1) | 10'da en az 9 | 10/10 | TAMAM | `sonuclar/S1_hafif.csv` |
| 3 Engeli geçme (S2) | 10'da en az 8 | 10/10 | TAMAM | `sonuclar/S2_hafif.csv` |
| 4 Kapalı yol (S3) | 5'te en az 4 | 5/5 | TAMAM | `sonuclar/S3_hafif.csv` |
| 5 CARLA | 10 dk çökmeden ≥ 10 kare/sn; S1–S3 | 102 kare/sn (en düşük 69); 10/10, 10/10, 5/5 | TAMAM | `sonuclar/S0_carla.csv`, `S1_carla.csv`, `S2_carla.csv`, `S3_carla.csv` |
| 6 Kahramanmaraş | Hiza medyan ≤ 2,0 m, p95 ≤ 2,5 m; hasar ve kapalı yollar yerinde | 1,65 m / 1,71 m; 64 kapalı yolun 62'si haritada | TAMAM | `sonuclar/harita_hizasi.csv`, `maras_esleme.csv` |
| 7 Bütün zincir | Aynı yolculuk bildirimli ve bildirimsiz, fark tabloda | Açık 5/5, kapalı 0/5 (iki simülatörde de) | TAMAM | `sonuclar/zincir_hafif.csv`, `zincir_carla.csv` |
| 8 Kontrol ve rapor | Rapor, video, tablo, test | `38 passed`; bağımsız denetim yapıldı | TAMAM | bu dosya |

"Kaçıncı sınav" hepsinde 1: hiçbir sınav yinelenmedi. Sınav senaryoları (tohum 1000+) ayar yaparken hiç kullanılmadı.

## 2. Sınav sayıları

| Sınav | Simülatör | Kaçıncı | Vardı | Ölçüt | Çarpma | Yol dışı | En yakın geçiş (m) | En çok taşma (m) |
|---|---|---|---|---|---|---|---|---|
| S1 | hafif | 1 | 10/10 | 9/10 | 0 | 0 | – | 0.31 |
| S1 | CARLA | 1 | 10/10 | 9/10 | 0 | 0 | – | 0.04 |
| S1 | hafif | geniş ölçüm | 60/60 | – | 0 | 0 | – | 0.38 |
| S2 | hafif | 1 | 10/10 | 8/10 | 0 | 0 | 0.25 | 0.37 |
| S2 | CARLA | 1 | 10/10 | 8/10 | 0 | 0 | 0.24 | 0.06 |
| S2 | hafif | geniş ölçüm | 59/60 | – | 0 | 1 | 0.27 | 0.56 |
| S3 | hafif | 1 | 5/5 | 4/5 | 0 | 0 | – | 0.39 |
| S3 | CARLA | 1 | 5/5 | 4/5 | 0 | 0 | 7.32 | 0.08 |
| S3 | hafif | geniş ölçüm | 59/60 | – | 0 | 1 | 6.52 | 0.53 |

S0 (10 dakika aralıksız sürüş, son ölçüm 592. saniyede): kare/sn ortanca 102, en düşük 69; sunucu belleği 3.14 → 3.11 GB; ekran kartı 3901 → 3822 MB; 51 hedef, 15061 m, çarpma 0

**Kahramanmaraş zinciri, hafif simülatör**

| Engel | Uydu bilgisi | Bildirim + yeni rota | Vardı mı | Süre (sn) | Yol (m) | Çarpma | Belirsiz yolda (m) |
|---|---|---|---|---|---|---|---|
| yok | var | açık | evet | 198 | 1144 | 0 | 1 |
| yok | yok | açık | evet | 451 | 1774 | 0 | 1 |
| 1 (moloz) | var | açık | evet | 239 | 1296 | 0 | 1 |
| 1 (moloz) | var | kapalı | hayır, durdu | 49 | 216 | 0 | 0 |
| 2 (beton bariyer) | var | açık | evet | 389 | 1807 | 0 | 209 |
| 2 (beton bariyer) | var | kapalı | hayır, durdu | 86 | 419 | 0 | 0 |
| 3 (konteyner) | var | açık | evet | 254 | 1309 | 0 | 1 |
| 3 (konteyner) | var | kapalı | hayır, durdu | 104 | 539 | 0 | 0 |
| 4 (devrilmiş ağaç) | var | açık | evet | 294 | 1392 | 0 | 128 |
| 4 (devrilmiş ağaç) | var | kapalı | hayır, durdu | 133 | 742 | 0 | 0 |
| 5 (araç) | var | açık | evet | 327 | 1698 | 0 | 123 |
| 5 (araç) | var | kapalı | hayır, durdu | 164 | 933 | 0 | 0 |

**Kahramanmaraş zinciri, CARLA**

| Engel | Uydu bilgisi | Bildirim + yeni rota | Vardı mı | Süre (sn) | Yol (m) | Çarpma | Belirsiz yolda (m) |
|---|---|---|---|---|---|---|---|
| yok | var | açık | evet | 199 | 1144 | 0 | 1 |
| yok | yok | açık | evet | 451 | 1772 | 0 | 1 |
| 1 (varil ve kutu) | var | açık | evet | 234 | 1291 | 0 | 2 |
| 1 (varil ve kutu) | var | kapalı | hayır, durdu | 50 | 218 | 0 | 0 |
| 2 (bariyer) | var | açık | evet | 388 | 1804 | 0 | 209 |
| 2 (bariyer) | var | kapalı | hayır, durdu | 86 | 419 | 0 | 0 |
| 3 (konteyner) | var | açık | evet | 254 | 1310 | 0 | 1 |
| 3 (konteyner) | var | kapalı | hayır, durdu | 104 | 541 | 0 | 0 |
| 4 (moloz yığını) | var | açık | evet | 292 | 1386 | 0 | 128 |
| 4 (moloz yığını) | var | kapalı | hayır, durdu | 133 | 742 | 0 | 0 |
| 5 (araç) | var | açık | evet | 329 | 1702 | 0 | 122 |
| 5 (araç) | var | kapalı | hayır, durdu | 163 | 933 | 0 | 0 |

- **Geniş ölçüm** sınavdan sonra, kod değiştirilmeden, 60'ar yeni senaryoyla yapıldı. İki yolculuk başarısız: kamyonun gövdesi yoldan 0,56 m ve 0,53 m taştı (sınır 0,50 m). Düzeltilmedi, ölçüt de gevşetilmedi.
- **Bildirim kapalı** satırında kamyonun yeni rota alması bizim tarafımızdan kapatıldı. Bu yüzden durması beklenen sonuçtur: bu bir işlev gösterimidir, etki ölçümü değil.
- Tablodaki engelleri **biz koyduk**; uydu bunları görmüyor.

## 3. Uydu bilgisi ne kazandırdı?

Tek bir yolculukta fark büyük görünüyor: uydu bilgisiyle 198 sn, onsuz 451 sn. **Bu tek örneğe bakıp "yarı yarıya kazandırıyor" denmemeli.** Bağımsız denetim bunu yakaladı, biz de 24 yeni rastgele yolculukla ölçtük (`sonuclar/uydu_farki_hafif.csv`):

| | Uydu bilgisi var | Uydu bilgisi yok |
|---|---|---|
| Vardı | 24/24 | 23/24 (biri yoldan taştı) |
| Yolda kapalı sokağa rastlayan yolculuk | 0 | 7 |
| Süre farkı | – | ortanca 0 sn, ortalama 36 sn, en çok 346 sn |

Yani fark çoğu yolculukta yok, bazılarında dakikalarca. Bir sınır daha var: sahnedeki enkazı da aynı uydu işaretlerinden kurduk. Yani bu ölçümde uydu hep haklı sayılıyor. Gerçekte modelin yanıldığı binalar olacak ve kazanç daha küçük çıkabilir.

## 4. Videolar (`videolar/`, git'e girmez)

| Dosya | Ne var |
|---|---|
| `S1_carla_1001_arka.mp4`, `_kus.mp4` | CARLA: A'dan B'ye sürüş |
| `S2_carla_1002_arka.mp4`, `_kus.mp4` | CARLA: bariyerin yanından geçiş |
| `S3_carla_1002_arka.mp4`, `_kus.mp4` | CARLA: yol kapalı, geri çıkıyor, yeni rotayla varıyor |
| `maras_carla_engel4_acik_*.mp4` | Kahramanmaraş yolları, bizim koyduğumuz engel, yeni rota |
| `maras_carla_engel0_uydusuz_*.mp4` | Aynı yolculuk, uydu bilgisi olmadan: iki kez çıkmaza giriyor |
| `S1_hafif.mp4`, `S2_hafif.mp4`, `S3_hafif.mp4`, `maras_hafif.mp4` | Hafif simülatör, kuş bakışı |
| `maras_harita.png`, `maras_rota.png` | Hasarlı binalar, kapalı yollar, rota ve engel yerleri |

## 5. Çalışmayanlar ve sınırlar

1. **Konum kusursuz sayılıyor.** Kamyon yerini tam biliyor. Kayma 0,3 m iken 20 yolculuğun 1'i, 0,6 m iken 12'si, 1,0 m iken 12'si yoldan taştı; hedefe sorunsuz varan sırasıyla 19, 7 ve 3 (`sonuclar/konum_hatasi_hafif.csv`). Hiçbirinde çarpma olmadı.
2. **Kapalı yol sınavı "başka yol varsa" koşuluyla.** Türkoğlu'nda denenen 58 engel yerinin 38'i, başka yol kalmadığı için baştan elendi (`sonuclar/s3_eleme.csv`). Öyle bir yerde kamyon "açık yol yok" deyip duruyor; bunun testi var.
3. **Alçak moloz görülmüyor.** Lidar 0,3 m'den alçak parçaları saymıyor; onları sahneye koymadık. Çukur ve çökmüş yol da yok.
4. **Bildirim karşılaştırması bir işlev gösterimi.** Kapalıyken kamyon tasarım gereği duruyor. Bildirimin başka araçlara yararı ölçülmedi.
5. **Sınırda kalan boşluklar.** Kural 3,30 m. Boşluk 3,20 m iken 20'de 5 kez yine de geçti, 3,35 m iken 20'de 4 kez geçmedi. Hiçbirinde çarpma olmadı (`sonuclar/sinir_bosluk_hafif.csv`).
6. **CARLA'daki kamyon küçük:** 5,2 m (şeride en rahat sığan). Hafif simülatörde S1–S3 sınavları 8 m'lik kamyonla, Maraş yolculukları iki simülatörde de 5,2 m'likle yapıldı. Dönemeyeceği kavşaklar baştan yasaklanıyor.
7. **Trafik, yaya, ışık yok.** Karşıdan gelen araç yalnız bir testte var.
8. **Hasar işaretleri model sonucu, kesin değil. Enkazın 9,4 m taşması varsayım.** "Belirsiz" yoldan geçen rotalar "açık" sayılmaz; kaç metre gidildiği tabloda.
9. **Maraş'taki A ve B noktaları projenin kendi noktaları değil.** Onlar varsayılan enkazın içinde kaldı; sabit tohumla başka bir çift seçildi. Binalar da sahnede yalnız yıkık olanlar için, beton blok olarak var.
10. **Sınavlar küçük.** 10/10 "her zaman çalışır" demek değildir; istatistikle ancak "büyük olasılıkla %69'un üstünde" denebilir. 5/5 için bu sınır %48.
11. **Hiza ölçüsü** haritanın OpenStreetMap'e uyduğunu gösterir, gerçek yola 1,7 m doğru olduğunu değil.

## 7. Bir sonraki tek adım

**Konum hatasına dayanıklılık.** Kamyon yerini lidar ve yol kenarına göre düzeltsin, 0,6 m kaymada yeniden ölçülsün. En zayıf nokta bu ve sonraki her şey buna bağlı.

Nasıl çalıştırılır: [CALISTIR.md](CALISTIR.md). Alınan kararlar: [KARARLAR.md](KARARLAR.md). Karşılaşılan sorunlar: [ENGELLER.md](ENGELLER.md).
