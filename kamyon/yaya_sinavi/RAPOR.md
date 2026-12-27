# Yaya denemesi raporu

27 Aralık 2026. **Yalnız simülasyon.** Ölçüt ve düzenek ölçümden önce gönderildi: [OLCUT.md](OLCUT.md) (`b583eae`; CARLA koşucusu `37e0b31`). Sürücü kodu değişmedi. Bunlar geliştirme tohumlarıdır, final değildir.

## 1. Sonuç
**Ölçüt (çarpma 0) tutmadı.**

| Nerede | Sürücü | Olay olan koşu | Durulabilir koşu | Çarpma, durulabilir | Çarpma, durulamaz |
|---|---|---|---|---|---|
| Hafif simülatör | T4 | 110 | 107 | **27** | 2 |
| Hafif simülatör | Kuzey (`041598a`) | 116 | 115 | **10** | 0 |
| CARLA | T4 | 15 | 15 | **1** | 0 |

- **T4'ün 27 çarpmasının hepsi yatan insan** (35 koşuda 27). Ayakta duran, yürüyen ya da koşan insana durulabilir hiçbir koşuda çarpmadı (72 koşu).
- **Kuzey'in sürücüsü** yola girip duran ve geri dönen yayaya 14 koşuda 7 kez, 25 cm'lik yatan insana 14 koşuda 2 kez çarptı; bir koşuda da arkadan yürüyen insan kamyona değdi.
- **CARLA'daki alçak engel algısı yatan insanı görüyor:** 9 koşunun 9'unda, 8,0–13,9 m kala (25 ve 30 cm'de 13,1–13,9 m; 45 cm'de 8,0–13,1 m). 45 cm'lik insanı normal engel algısı daha önce, 15,9–19,5 m'den görüyor. Yine de bir koşuda yanından geçerken değdi.

## 2. Hafif simülatör, durum başına
Her durumdan tohum 0–9. T4 dört durumda bazı koşularda başka sokaktan gittiği için olay olmadı; o durumlarda iki sürücüye de tohum 10–13 eklendi. Bütün koşular tablodadır.

| Durum | Sürücü | Koşu | Olay olan | Durulamaz | Çarpma (durulabilir) | Çarpma (durulamaz) | En yakın mesafe, çarpmayan koşular (m) |
|---|---|---|---|---|---|---|---|
| Yatan, 25 cm | T4 | 14 | 12 | 0 | **12** | 0 | – |
| | Kuzey | 14 | 14 | 0 | **2** | 0 | 0,29 |
| Yatan, 30 cm | T4 | 14 | 13 | 0 | **12** | 0 | 0,08 |
| | Kuzey | 14 | 14 | 0 | 0 | 0 | 0,27 |
| Yatan, 45 cm | T4 | 10 | 10 | 0 | **3** | 0 | 0,07 |
| | Kuzey | 10 | 10 | 0 | 0 | 0 | 0,33 |
| Koşan çocuk | T4 | 10 | 10 | 0 | 0 | 0 | 1,19 |
| | Kuzey | 10 | 10 | 0 | 0 | 0 | 1,87 |
| Koşan yetişkin | T4 | 10 | 10 | 0 | 0 | 0 | 0,82 |
| | Kuzey | 10 | 10 | 0 | 0 | 0 | 1,89 |
| Ortada durup dönen | T4 | 14 | 13 | 0 | 0 | 0 | 1,14 |
| | Kuzey | 14 | 14 | 0 | **7** | 0 | 2,01 |
| Enkaz arkasından çıkan | T4 | 10 | 10 | 3 | 0 | 2 | 0,21 |
| | Kuzey | 10 | 10 | 1 | 0 | 0 | 0,53 |
| Önde aynı yönde yürüyen | T4 | 10 | 10 | 0 | 0 | 0 | 0,56 |
| | Kuzey | 10 | 10 | 0 | **1** | 0 | 0,12 |
| Art arda üç kişi | T4 | 10 | 10 | 0 | 0 | 0 | 0,92 |
| | Kuzey | 10 | 10 | 0 | 0 | 0 | 2,25 |
| Geri giderken arkadan geçen | T4 | 14 | 12 | 0 | 0 | 0 | 1,07 |
| | Kuzey | 14 | 14 | 0 | 0 | 0 | 1,05 |

- Çarpma hızı: T4 25 cm'de 7,0–7,4 m/sn (hiç fren yok), 30 cm'de 3,5–6,4, 45 cm'de 2,4–3,3 m/sn. Kuzey dönen yayada 0,2–2,8 m/sn, 7 değmenin 6'sı gövdenin yanıyla.
- Hakemin denetimi: insanın lidar noktaları silinen `KOR` sürücüsü 10 durumun 10'unda da çarptı (tohum 90).
- Sürücü hatası (kod çökmesi), başka cisme çarpma ve yanlış "kapalı" bildirimi yok.

## 3. CARLA (T4, büyük kamyon, Town01 ve Town02)
Yatan insan için **gerçek yaya modeli yatırılabildi**, yerine başka cisim kullanılmadı. Yüksekliği her koşuda lidarla ölçüldü.

| Durum | Koşu | Çarpma | En yakın, çarpmayan (m) | İlk kez engel sayıldığı uzaklık (m) |
|---|---|---|---|---|
| Yatan, 25 cm | 3 | **1** (2,8 m/sn) | 0,40 | 13,0 – 13,4 |
| Yatan, 30 cm | 3 | 0 | 0,16 | 13,1 – 13,4 |
| Yatan, 45 cm | 3 | 0 | 0,07 | 15,9 – 19,5 |
| Koşan çocuk (model boyu 1,24 m) | 3 | 0 | 1,28 | – |
| Koşan yetişkin (1,82 m) | 3 | 0 | 1,46 | – |

- Değen koşu (tohum 3) inceleme için yinelendi ve o kez 0,41 m'den geçti. Yani CARLA koşusu birebir yinelenmiyor ve çarpma sınırdaki bir geçişten çıkıyor. İlk sonuç geçerli sayıldı.
- CARLA'da kamyon olay yerine 5 m/sn ile geldi, hafif simülatörde 7 m/sn ile. Koşullar aynı değildir.
- İlk CARLA koşusu yarıda kesildi (1 satır, çarpma yok, 0,16 m): yaya modelinin yatıp yatmadığı ölçülmüyordu. Denetim eklendi, baştan koşuldu; o satır tabloda yok.

## 4. Çarpmaların nedeni (kodda)

**T4, 25 ve 30 cm: hafif simülatörde yatan insan sürücüye hiç ulaşmıyor.**
- `beyin/zemin.py:10` ve `:27`: yerden 0,3 m'den alçak noktalar engel sayılmıyor (`ortak/bizim.py:115` buradan geçiriyor).
- `ortak/bizim.py:118`: `Gozlem` alçak noktalar (`alcak`) olmadan kuruluyor; `beyin/karar.py:968` bu yüzden alçak engel adımını hiç çalıştırmıyor. CARLA bağlantısı aynı bilgiyi veriyor (`sim_carla/sim.py`, `_alcak`). Yani 25–30 cm'deki sonuç beynin değil, **hafif bağlantının** eksiğidir ve ortak sınavlarda da vardı.
- 30 cm tam eşikte: nokta gürültüyle eşiği aşıyor, insan ancak 2,6–5,9 m kala engel oluyor.

**T4, 45 cm: görüyor ama geç doğruluyor.**
- `beyin/algi.py:10` ve `:134-137`: engel için art arda 5 tarama gerekiyor ve insan **tek bir taramada** görünmezse sayaç siliniyor. Uzaktayken lidar halkaları insanı ara ara kaçırıyor. Örnek (tohum 9): sayaç 10,9 m'de 4'e çıkıyor, 10,1 m'de sıfırlanıyor, 5'e ancak 6,5 m'de ulaşıyor. Çarpan üç koşuda doğrulama 5,8, 6,9 ve 6,5 m'de. 7,4 m/sn'den tam frenle durmak 7,3 m ister.

**T4, CARLA'daki değme (en olası neden; tek koşu):**
- `beyin/karar.py:399`: yanından geçiş, bilinen noktalara 0,32 m boşlukla kabul ediliyor. `beyin/algi.py:79-84` gövdeyi seyrek noktalarla saklıyor, insanın köşesi en yakın noktadan 0,5 m'ye kadar uzakta kalıyor. Ölçülen: planın bildiği boşluk 0,51 / 0,34 / 0,60 m iken gerçek gövdeye boşluk 0,40 / 0,07 / 0,31 m (tohum 3, 2, 7; `carla_neden.py`).
- Ayrıca kamyon yatan insanı sıradan enkaz sayıyor ve yanından yaklaşık 10 km/sa ile geçiyor.

**Kuzey, ortada durup dönen yaya (7):**
- `sim/algi.py:139-147`: tahmin yalnız düz çizgi ve hız 0,35 m/sn'den büyükken var; duran yayanın önü boş sayılıyor.
- `sim/surucu.py:151` ve `sim/planla.py:12`: insan kavramı yok; yaya enkaz gibi 0,10 m boşlukla geçilecek engel. Kamyon 1–3 m/sn ile yanından geçerken yaya geri dönüyor.

**Kuzey, 25 cm (2):** `sim/algi.py:30`, eşik 0,25 m; insan tam eşikte, geç görünüyor.

**Kuzey, önde yürüyen (1):** kamyon yayayı geçip durmuş; 1 m/sn ile yeniden kalkarken arkadan 1,2 m/sn yürüyen yaya kamyonun arkasına değmiş. Kamyonun suçu sayılması tartışılır, ölçüte göre çarpmadır.

**T4, enkaz arkası (2, durulamaz):** kusursuz sürücü de duramazdı. Kamyon görüşü kapalı enkazın yanından 7 m/sn ile geçiyor.

## 5. Kaç metreden görünüyor? (hafif, kamyon dururken; `gorme.py`)
İnsandan en az bir engel noktası kalan taramaların yüzdesi (60 tarama). Arada boş çıkan uzaklıklar iki lidar halkasının arasına denk geliyor.

| Boy (cm) | Sürücü | 4 m | 5 m | 6 m | 7 m | 8 m | 10 m | 12 m | 15 m | 20 m |
|---|---|---|---|---|---|---|---|---|---|---|
| 25 | T4 | %0 | %0 | %2 | %0 | %0 | %0 | %0 | %0 | %0 |
| 25 | Kuzey | %100 | %100 | %100 | %100 | %3 | %0 | %100 | %0 | %0 |
| 30 | T4 | %100 | %100 | %100 | %100 | %0 | %0 | %67 | %0 | %0 |
| 30 | Kuzey | %100 | %100 | %100 | %100 | %3 | %0 | %100 | %0 | %0 |
| 45 | T4 | %100 | %100 | %100 | %100 | %100 | %100 | %67 | %100 | %0 |
| 45 | Kuzey | %100 | %100 | %100 | %100 | %100 | %100 | %100 | %100 | %0 |

## 6. Öneriler (yazılmadı, Yusuf'un kararı)
1. `ortak/bizim.py`: alçak noktaları CARLA bağlantısındaki gibi `Gozlem.alcak` ile vermek. En çok çarpmayı bu giderir.
2. `beyin/algi.py`: tek kaçırmada sayacı silmek yerine azaltmak ya da "son 8 taramanın 5'i" demek. Kuşkulu ama doğrulanmamış nokta yoldaysa önceden yavaşlamak.
3. `beyin/karar.py`: alçak engelde boşluğu büyütmek (örneğin en az 0,8 m) ve insan boyutundaki alçak cismi "insan olabilir" sayıp yanından geçmek yerine durup bildirmek.
4. Görüşü kapatan enkazın yanında yavaşlamak (enkaz arkası durumu).
5. Kuzey'in sürücüsü: duran ya da az önce hareket etmiş küçük cismin çevresinde en az 1 m boşluk ve yaya çekilene kadar beklemek.

Her değişiklik yanlış alarmı artırabilir; geliştirme seti yeniden koşulmalıdır.

## 7. Final (şimdi koşulmadı)
Tohum **70000–70009** (hafif, iki sürücü) ve **70000–70005** (CARLA) ayrıldı, hiçbiri koşulmadı. Yusuf'un düzeltmesinden sonra bir kez:

```bash
cd kamyon && bash yaya_sinavi/final.sh
```

CARLA sunucusu 2000 portunda açıksa o bölüm de koşulur, değilse atlandığını yazar. Sonuç dosyası varsa ikinci kez koşmaz.

Komutun yolu 70000'li tohumlara dokunmadan denendi: 45 cm, geliştirme tohumu 90–99, T4 10 koşuda 2 çarpma, Kuzey 0. Bu koşular Bölüm 1 ve 2'deki sayılara katılmadı; CARLA'nın final yolu denenmedi.

## 8. Yusuf'un testleri ve kurulum
Python 3.10.12, `uv` ile ayrı ortam (`kamyon/ortam`). On test dosyası ayrı ayrı çalıştırıldı: **103 geçti, 7 atlandı** (OSM ham verisi ve model işaretleri depoda yok), **1 beklenen kusur** (gecikme), hata yok. Bu klasörün testleri: 14 geçti (`./py -m pytest -q yaya_sinavi/test_yaya.py`).

## 9. Sınırlar
- Yayalar kamyonu görüp kaçmıyor, yalnız duran kamyona yürümüyor. Gerçek yaya farklı davranır.
- 25 ve 30 cm iki sürücünün eşiklerine (0,30 ve 0,25 m) tam denk geliyor; birkaç santim fark sonucu değiştirir.
- Yatan insan hafif simülatörde düz tepeli bir kutudur; giysi, kol, bacak yoktur.
- Durum başına 10–14 koşu azdır; çarpma çıkmayan durum "güvenli" demek değildir.
- Durulamaz tanımı 0,3 sn tepki varsayar. CARLA'da yalnız iki durum denendi, konum hatası da farklıdır (0,6 m sabit).
