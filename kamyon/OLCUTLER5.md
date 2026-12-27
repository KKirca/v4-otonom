# Beşinci (son) turun ölçütleri

27 Aralık 2026, 03:55. **Ölçümlerden önce yazıldı ve commit edildi; sonuca göre değişmez.**
Kaynak: Kuzey'in yaya denemesi, dal `yaya-sinavi`, `7ca708e`, `yaya_sinavi/RAPOR.md`. Onun dosyaları değiştirilmez.

**Tohumlar.** Geliştirme 0–99. Bizim sınavlar 80000 ve üstü. **70000–79999 Kuzey'in final sınavına ayrıldı: hiç koşulmaz; `final.sh` ve `--final` çalıştırılmaz.**

## Düzeltmeler (yeni ayar `T5`; `T4` aynen kalır)
Her parça `beyin/ayar.py` içinde ayrı anahtarla açılır, testi önce yazılır.

| No | Ne | Nasıl anlaşılır |
|---|---|---|
| 1 | Hafif bağlantı alçak noktaları (`Gozlem.alcak`) ham lidardan çıkarır; gerçek konum kullanılmaz | T4 eski sonuçları birebir üretir; T5'te 25 cm'lik cisim en az 8 m'den görülür |
| 2 | Tek kaçırmada sayaç silinmez: son 8 taramanın 5'i. Doğrulanmamış nokta yoldaysa önceden yavaşlanır | birim testi |
| 3 | İnsan boyunda alçak cisim "yatan insan olabilir": gerçekte en az 0,8 m kalacaksa en çok 1,5 m/s ile geçilir, kalmayacaksa durulur, bildirilir, başka yol aranır. Seyrek nokta payı 0,3 m, yani bilinen noktalara en az 1,1 m | yaya ölçümünde en yakın mesafe ve geçiş hızı yazılır |
| 4 | `_guvenli` izlenen yaya ve araçları da görür | yola 10, 11, 12 m kala giren koşan insan (geliştirme, 0–29) |
| 5 | Görüşü kapatan yüksek enkazın yanından yavaş geçilir | birim testi |
| 6 | Virajda iki kez sayılan 0,2 sn gecikme | xfail testi normal teste döner; genel geliştirme setini kötüleştirirse geri alınır |

## Ölçümler ve kabul
**a) Yaya, geliştirme.** `yaya_sinavi/kos.py`, 10 durumun hepsi, tohum 0–29, T4 ve T5 (600 koşu). Çarpma ve "durulamaz" tanımı Kuzey'in `OLCUT.md` dosyasındaki gibi. **Kabul: T5'te durulabilir koşuda çarpma 0.** `KOR` denetimi (insanı göremeyen T5) çarpmalı. Ek: 10, 11, 12 m kala giren koşan yetişkin ve çocuk, tohum 0–29; durulabilir koşuda çarpma 0.
**b) Yanlış alarm.** İnsansız, engelsiz yolda en az 5 km, hafif simülatör ve CARLA ayrı ayrı. Yazılacaklar: km, gereksiz durma (hedef dışında hızın 0,1 m/s altına inmesi), "insan olabilir" sayısı. **Kabul: kaldırımdan doğan "insan olabilir" 0; gereksiz durma 5 km'de en çok 1.** Ayrıca enkazlı yollarda kaç enkazın "insan olabilir" sayıldığı yazılır (kabul şartı değil).
**c) Genel sınav.** 120 yeni senaryo (iki üreteçten 60'ar, tohum 80000–80019) × 2 konum hatası, T5 ve T4, OLCUTLER4'teki hakem ve ölçüler. Kod önce dondurulur. **Kabul: T5'in temiz varışı (teker ≤ 0,30 m) T4'ten en çok 3 koşu az; T5'te çarpma 0.** Tutmazsa geliştirmede düzeltilir ve yeni tohumlarla (81000+, 82000+) yinelenir; en çok 3 sınav, hepsi yazılır.
**d) CARLA.** Büyük kamyon, 0,6 m konum hatası, T5. S1, S2, S3'ten 5'er (tohum 83000–83004): her birinde ≥ 4/5, çarpma 0. Yatan insan (25, 30, 45 cm) ve koşan insan: Kuzey'in koşucusuyla geliştirme tohumlarından en az 10'ar; durulabilir koşuda çarpma 0.

**Varsayılan.** a, b, c ve d'nin kabulü tutarsa T5 varsayılan olur. 3 sınavdan sonra hâlâ tutmazsa varsayılan T4 kalır ve olduğu gibi yazılır.

**Sınırlar (baştan belli).** Yayalar benzetimdir; yatan insan hafif simülatörde düz tepeli kutudur. Kuzey'in final sınavı bizim göremediğimiz tohumlarda, bizden bağımsız yapılır.
