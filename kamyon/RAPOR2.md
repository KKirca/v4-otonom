# Rapor 2 — Otonom kamyon, ikinci tur (26 Aralık 2026)

**Sonuç, 6 satırda**

1. Kamyon **simülasyonda** çok daha sağlam: 1500 yeni yolculuğun 1497'sinde vardı, çarpma olmadı. Konum hatası da eklenince bu oran %96'ya iniyor.
2. İlk turun en büyük açığı kapandı. Kamyon kaldırımı görüp yerini düzeltiyor: konum hatası verilen 90 yolculuğun 90'ı vardı, düzeltme kapalıyken 29'u.
3. **Asıl katkı:** kamyon artık yanılan bir uyduya ne kadar güveneceğini hesaplıyor. **Bu kazanç sonraki turlarda büyük ölçüde kayboldu.** Uydusuz sürüşe göre 8–18 saniyeye indi ve çoğu durumda kesin değil; gerçek yıkık binalarla ise hiç görülmedi. İlk ölçümdeki 34 saniyenin çoğu, benzetimin zarı yol yerine bina başına atmasından geliyordu ([RAPOR3.md](RAPOR3.md)).
4. Uydu %40 ya da daha az doğruysa bugünkü kural zaman **kaybettiriyor**. Yeni yöntemde hiçbir doğrulukta kesin bir kayıp görülmedi.
5. Büyük kamyon, insan, hareketli araç ve 15 santimlik enkaz CARLA'da çalıştı. Ama 7,9 metrelik kamyon Kahramanmaraş merkezinde yolların yalnız %6'sına girip çıkabiliyor.
6. Hiçbiri gerçek araçta ya da gerçek hasar haritasında denenmedi.

## 1. Aşamalar

| Aşama | Ölçüt (ölçümden önce yazıldı) | Sonuç | Durum | Kanıt |
|---|---|---|---|---|
| 9 Konum düzeltme | 6 satırlık tablo + CARLA 9/10, 8/10, 4/5 | konum hatası varken 90/90 (düzeltme kapalı 29/90), hatasız 20/20; CARLA 25/25 | GEÇTİ (1. sınavda iki satır kaldı) | `sonuclar/konum_hafif.csv`, `konum_carla.csv` |
| 10 Sağlamlık | S1–S3 500'er, en az %98, çarpma 0 | %99,8 · %99,6 · %100; çarpma 0. Gezen konum hatasıyla 288/300 | GEÇTİ | `saglamlik_*.csv` |
| 12 Yanılan uyduyla rota | tablo ve güven aralıkları | Maraş oranlarında kesin kazanç, İslahiye'de kesin değil | GEÇTİ | `uydu_*.csv` |
| 13 Bildirimin değeri | tablo | günde 71 sn ve 1,06 çıkmaz | GEÇTİ | `bildirim_degeri.csv` |
| 14 Gerçekçi Kahramanmaraş | en az 15 kare/sn; 12 yolculukta en az 11, çarpma 0 | 59–89 kare/sn; 11/12, çarpma 0 | GEÇTİ | `maras_gercekci.csv` |
| 15 Canlı panel | tek komut, internetsiz, üç kayıt sonuna kadar | hepsi | GEÇTİ | `tests/test_panel.py` |
| 11 Gerçek boy kamyon | S1 9/10, S2 8/10, S3 4/5, çarpma 0 | 10/10, 10/10, 4/5, çarpma 0 | GEÇTİ | `buyuk_kamyon_carla.csv`, `dar_sokak.csv` |
| 16 İnsan ve hareketli araç | çarpma 0; en az 16/20; insan yüzünden "kapalı" 0 | 20/20; alçak enkaz algısı da açıkken yeni senaryolarla yine 20/20. Çarpma 0, "kapalı" 0 | GEÇTİ | `insan_carla.csv` |
| 17 Alçak enkaz | 15–30 cm'de 9/10; 2 km'de yanlış alarm 0 | 2. sınav 9/10 ve 2,64 km'de 0; son sürüm 10/10 ve 2,42 km'de 0 | GEÇTİ (1. sınavda kaldı) | `alcak_carla.csv` |
| 18 Fikir laboratuvarı | 12 fikir, 3 deneme | 15 fikir; ikisi ölçütü geçmedi, biri geçti | GEÇTİ | `FIKIRLER.md` |
| 19 Gelişim döngüsü | 3 tur kazanç yoksa dur | 3 düzeltme de kazandırmadı, duruldu | GEÇTİ | `DONGU.md` |
| 20 Kontrol, video, rapor | denetim, testler, ortak sınav, video, rapor | yapıldı | GEÇTİ | bu dosya, `senaryolar/`, `videolar/tanitim.mp4` |

## 2. Asıl katkı: yanılan uyduyla rota

**Soru.** Uydu modeli bazı sağlam binaları yıkık sanıyor, bazı yıkıkları da kaçırıyor. Kamyon ona ne kadar güvenmeli?

**Yöntem.** Kamyon her riskli yer için "kapalı olma olasılığı" tutuyor. Yolu seçerken yalnız uzunluğa değil, "kapalı çıkarsa kaç dakika kaybederim?" sorusuna da bakıyor. Bir yeri görünce olasılık değişiyor: kapalıysa kapanıyor, geçtiyse açılıyor.

> **Düzeltme (tur 3):** Aşağıdaki tablo, kapanma zarı **bina başına** atılan eski benzetimin sonucudur. Etiketler yol başına verilmişti. Aynı 400 yolculukta zar yol başına atılınca uydusuz sürüşe göre fark Maraş'ta −28'den −2'ye (−16…+12), İslahiye'de −20'den −8'e (−20…+5) indi (`sonuclar/oran_ayristir.csv`). Güncel tablo: [RAPOR3.md](RAPOR3.md).

**Nasıl ölçtük.** Gerçek hasar haritamız yok. Ölçülmüş yanılma oranlarına göre rastgele hasar dünyaları ürettik ve beş yöntemi aynı dünyalarda, aynı yolculuklarda yarıştırdık. Her satır 200 yolculuk.

| Yöntem | Vardı | Ortalama süre | En kötü %10 | Çıkmaz / yolculuk | Uydusuza göre fark (%95 aralık) |
|---|---|---|---|---|---|
| **Maraş oranları** (işaretlerin %47'si doğru, yıkıkların %65'i bulunuyor) | | | | | |
| Uydu yok | 200/200 | 272 sn | 676 sn | 1,16 | – |
| Bugünkü kural (S7) | 100/200 | 1014 sn* | 1800 sn* | 0,28 | +742 (+634…+850)* |
| S7, yol kalmazsa uyduyu bırakır | 200/200 | 267 sn | 660 sn | 0,82 | −5 (−20…+9) |
| **Yeni yöntem** | 200/200 | 239 sn | 516 sn | 0,59 | **−34 (−49…−20)** |
| Gerçeği baştan bilen (ulaşılamaz) | 200/200 | 189 sn | 300 sn | 0 | −83 (−104…−64) |
| **İslahiye oranları** (%76 doğru, %46 bulunuyor) | | | | | |
| Uydu yok | 200/200 | 261 sn | 593 sn | 1,14 | – |
| Bugünkü kural (S7) | 163/200 | 525 sn* | 1800 sn* | 0,66 | +264 (+183…+352)* |
| S7, yol kalmazsa uyduyu bırakır | 200/200 | 253 sn | 586 sn | 0,88 | −8 (−23…+8) |
| **Yeni yöntem** | 200/200 | 247 sn | 576 sn | 0,76 | −14 (−30…+4), kesin değil |
| Gerçeği baştan bilen (ulaşılamaz) | 200/200 | 184 sn | 295 sn | 0 | −77 (−95…−61) |

\* Varamayan yolculuk 1800 sn sayıldı; S7'nin farkı neredeyse tümüyle bu cezadan geliyor. Vardığı yolculuklarda S7 uydusuzdan ~20 sn hızlı, yeni yöntemden 2–14 sn yavaş.

Yeni yöntemin yedekli S7'ye göre farkı: Maraş'ta −28 sn (−42…−15), İslahiye'de −6 (−17…+4).

![Uydu doğruluğu ve kazanç](sonuclar/uydu_grafik.png)

**Doğru okumak için:**
- Fark ortalamadır. Yolculukların çoğunda iki yöntem aynı yolu seçiyor, ortanca fark 0. Maraş'taki kazancın yarısından çoğu 10 uzun yolculuktan geliyor. İşe yaradığı yer burası: kötü günü kısaltıyor.
- "Yıkık bina yolu yüzde kaç kapatır?" sorusunun cevabı (%50) yalnız 36 yoldan ölçüldü ve "kısmen kapalı" 23 yolu saymıyordu; onlarla oran %31 ile %69 arasında bir yerde (tur 3). Eski benzetimde oran gerçekte %25 ise **kazanç sıfıra iniyor**, %75 ise 40 saniyeye çıkıyor. Kayıp hiçbirinde görülmedi (`sonuclar/uydu_pi_duyarlilik.csv`).
- Üreten de sürüş yapan da aynı oranları biliyor; bu kamyona avantajdır. Kamyona öbür ilçenin oranlarını verince Maraş'ta −29 saniye, İslahiye'de −14 (kesin değil) kaldı.
- S7'nin yolculukların yarısını "yol yok" diye bitirmesinde 1 km'lik karenin küçüklüğü önemli pay taşıyor. Projenin daha geniş haritadaki ölçümünde bu oran %10'du. Bu yüzden asıl rakip, yol kalmayınca işaretleri bırakan "yedekli S7".
- 144 yolculuğu tam sürüşle de koştuk: hepsi vardı, çıkmaz sayısı 142'sinde benzetimle aynı çıktı. Tam sürüş benzetimden %10 kısa sürüyor. Bu 24'er yolculuklu küçük kümede Maraş'ta −61 saniye (−103…−25), İslahiye'de +30 (−22…+113) çıktı; ikincisi kesin değil.
- CARLA'daki üç yolculuk örnektir, kanıt değildir: 6 sürüşün 5'i vardı.

## 3. Bildirim ne kazandırdı?

Aynı gün art arda 5 sefer, 50 gün. Bir grupta her sefer öncekilerin gördüklerini biliyor.

| | Bildirim paylaşılmıyor | Paylaşılıyor | Kazanç (%95 aralık) |
|---|---|---|---|
| Uydu var, gün toplamı | 1331 sn | 1261 sn | 71 sn (33…112) |
| Uydu var, günlük çıkmaz | 3,66 | 2,60 | 1,06 (0,56…1,74) |
| Uydu yok, gün toplamı | 1445 sn | 1354 sn | 91 sn (32…162) |

Ortanca günde kazanç yalnız 7 saniye; büyük kazanç az sayıda kötü günden geliyor. Sefer sefer bakınca 3. ve 4. seferde kesin, 2. ve 5. seferde değil.

## 4. İlk tur ile bu turun farkı

| | İlk tur | Bu tur |
|---|---|---|
| Konum 0,6 m yanlışken varan (S2, hafif) | 7/20 | 20/20 |
| En büyük ölçüm | 60'ar yolculuk (178/180) | 500'er yolculuk (1497/1500) |
| Uydu yanılırsa | hiç sınanmamıştı | ölçüldü, yeni yöntem yazıldı |
| Yanlış kapatılmış yol | hep kapalı kalıyordu | geçilince açılıyor |
| CARLA'daki kamyon | 5,2 m | 7,9 m |
| İnsan, hareketli araç | yoktu | 40/40, çarpma 0 |
| En alçak görülen enkaz | 30 cm | 15 cm (10 cm'liği bazen) |
| Kahramanmaraş sahnesi | gri küpler | 1555 bina, uydu fotoğrafı zemin |
| Lidar kesilirse | kör sürüyordu | duruyor |
| Test sayısı | 38 | 68 |

Bütün yeni özellikler `beyin/ayar.py` içindeki anahtarlarla kapanıyor. Kapalıyken ilk turun sınav yolculukları birebir aynı çıkıyor (otomatik test 5, denetçi ayrıca 10 yolculukla sınadı).

## 5. İşe yaramayanlar

- **Yan sokağa bakmak:** çıkmazları azalttı (0,73 → 0,62) ama süreyi kesin biçimde kısaltmadı (−2 sn; −5,7…+2,0). İlk sınavı bizim kod hatamız bozmuştu, denetçi buldu; düzeltince de ölçütü geçmedi.
- **Varış saatini aralıkla söylemek:** aralık fazla geniş çıktı (gerçeğin %90'ını içeriyor, hedef %80'di).
- **"Hangi yolu önce açalım?" için benzetim:** rastgeleden iyi (+95 sn) ama "en işlek yolu aç" kuralı daha iyi (+242 sn). Basit kural kazandı.
- **Sağlamlık döngüsünde üç düzeltme:** 289/300 → 290, 291, 289. Üçü de kapalı kaldı. Kalan hataların çoğu, kaldırımın haritadan sapmasından geliyor (`DONGU.md`).
- **Birleşince çıkan hata:** insan algısı ve alçak enkaz algısı ayrı ayrı sınavı geçmişti. İkisi birlikte açılınca kamyon insanın ayaklarını "alçak enkaz" sanıp yolu kapalı bildirdi. Bunu tanıtım videosunu çekerken gördük, düzelttik ve birlikte yeniden sınadık.
- **İlk sınavda kalanlar:** konum düzeltme (iki satır) ve alçak enkaz (kaldırımı engel sandı). İkisi de düzeltilip yeni senaryolarla yeniden sınandı; ilk sonuçlar CSV'lerde duruyor.

## 6. Bağımsız denetim

Ayrı bir denetçi sayıları CSV'lerden yeniden hesapladı ve rastgele seçtiği yolculukları yeniden koştu. Sayılar tuttu, kamyonun gerçeği gördüğüne dair iz bulunmadı, ölçütler ölçümden sonra gevşetilmemişti. Bulduğu eksikler düzeltildi:
- Yan sokak benzetimindeki eksik adım giderildi, yeniden ölçüldü.
- Durum tablosuna yazmadığımız olumsuz sonuçlar eklendi.
- Yeni özellikleri korumayan testler yazıldı: denetçinin yakalanmayan 6 bozmasının 6'sı artık yakalanıyor.

## 7. Sınırlar

1. **Yalnız simülasyon.** 500 yolculukta 0 çarpma, "çarpma olasılığı büyük ihtimalle %0,6'nın altında" demektir. CARLA'daki 40 insan ve araç senaryosunda bu sınır %7'dir.
2. **Hasar dünyaları üretilmiş.** Gerçek hasar haritası değildir. Saniye cinsinden kazançlara güvenmeyin; hangi yöntemin daha az takıldığı daha güvenilir.
3. **Kusursuz konum ile hatalı konum ayrı okunmalı:** 1497/1500 kusursuz konumla, 288/300 gezen konum hatasıyla. Bozma deneyleri de kusursuz konumla yapıldı.
4. **Kaldırım ya da asfalt kenarı hiç yoksa** konum düzeltme çalışmaz.
5. **İnsan ayrımı yalnız boy ve hareketle.** Yerde yatan insan "engel" sayılır: kamyon çarpmaz ama insan olduğunu bilmez. En yakın geçiş 0,49 m oldu. 40 senaryonun 23'ünde yavaşlamak yetti, durmak gerekmedi.
6. **Büyük kamyon Kahramanmaraş'a sığmıyor.** Haritadaki genişlik varsayımıyla ve manevra yapmadan. Maraş ölçümleri 5,2 m'lik araçla yapıldı; büyük kamyon orada yalnız tanıtım yolculuğunu sürdü.
7. **Sahne temsili.** Bina yükseklikleri ve görünüşleri varsayım, zemin düz. Bina izlerinin çoğu depremden sonra çizilmiş haritadan.
8. **Çukur, eğim, gece, yağmur, trafik ve artçı deprem yok.** CARLA'nın yol yüzeyi delinemediği için çukur denenmedi.
9. **Alçak enkaz özelliği yalnız CARLA kasabalarında sınandı.** Kahramanmaraş sahnesinde CARLA'nın ürettiği yollarda kaldırım parçaları yer yer yolun içine taşıyor (şerit noktalarının yaklaşık %1'i). Kamyon bunları haklı olarak engel sayıp durdu. Bu yüzden Maraş tanıtım yolculuğunda bu özellik kapalıydı.
10. **Lidar yerleşimi araca göre değişti.** Büyük kamyonda tek tavan lidarı önünü göremiyordu; öne ve arkaya birer lidar kondu.

## 8. Sıradaki tek adım

**Gerçek hasarla sınamak.** Yeni rota yöntemini, gerçek yol durumu bilinen **başka** bir ilçede sınamak. (Tur 3 düzeltmesi: burada önce İslahiye'yi önermiştik; %50 oranı zaten İslahiye etiketlerinden geldiği için orada sınamak kendi kendini doğrulamak olurdu.)

---
Videolar ve görseller: `videolar/tanitim.mp4`, `videolar/dar_sokak_maras.png`. Panel: `bash goster.sh panel`. Komutlar: [CALISTIR.md](CALISTIR.md). Zor sorular: [JURI_SORULARI.md](JURI_SORULARI.md). Fikirler: [FIKIRLER.md](FIKIRLER.md). Kararlar: [KARARLAR.md](KARARLAR.md). Ölçütler: [OLCUTLER2.md](OLCUTLER2.md). Kaynaklar: [KAYNAKLAR.md](KAYNAKLAR.md).
