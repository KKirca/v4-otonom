# Tasarım

Bütün sürüş kodu bu klasördedir ve bu proje için yazıldı. Hazır kütüphaneler yalnız genel hesap için: numpy, scipy (en iyileme, Dijkstra), shapely (geometri), networkx (graf), OpenCV (uzaklık haritası, çizim). CARLA `agents`, Traffic Manager, Autoware, Nav2 ya da başka sürüş projesi kullanılmadı.

## Akış
```
rota (kavşak listesi) → rota.py → referans.py (kamyonun dönebileceği çizgi)
lidar noktası → algi.py (zemin ayır, engel haritası, hareketli izle)
uydu + teker + dönme → konum.py (Kalman)
hepsi → surucu.py: planla.kafes (saniyede 5) → kontrol.uzamsal → direksiyon, gaz/fren
takıldı → 4 s sonra planla.hibrit (ileri-geri manevra) → olmadı → 14 s sonra yol KAPALI: bildir, geri çık, yeni rota
```
`surucu.py` simülatörü bilmez. Basit ortam (`kosu.py`) ve CARLA (`carla_kosu.py`) aynı sınıfı kullanır. Sürücü engellerin yerini hiçbir yerden almaz, yalnız lidar noktası alır; noktaların etiketi yoktur. Yol ağı ve yol genişliği haritadan bilinir.

## Seçimler ve ölçümler
Ölçüm: `python -m sim.karsilastir` (yalnız geliştirme tohumları).

### 1. Gidilecek çizgi: elastik şerit
Kamyon keskin köşeyi yol ortasından dönemez. Çizgi; yumuşaklık, en çok eğrilik (0,155 1/m) ve dört tekerin yolda kalması birlikte en iyilenerek bulunur.

| Yöntem | Eğriliği kamyona uygun | Tekerler hep yolda | Süre (s) |
|---|---|---|---|
| Gauss yumuşatma, dar | 0 / 40 | 40 / 40 | 0,0 |
| Gauss yumuşatma, geniş | 22 / 40 | 40 / 40 | 0,0 |
| **Elastik şerit** | **40 / 40** | **40 / 40** | 0,5 |

Yaklaşık 120°'den keskin dönüş 6,4 m'lik yolda tek hamlede dönülemiyor. Bu yüzden rota araması (`rota.py`) 118°'den keskin dönüşü ve U dönüşünü baştan eler. dr'nin A*'i kavşak üzerinden arar, dönüş açısını göremez; burada durum "gelinen yol"dur. Maliyet dr'nin `edge_cost`'udur, dr değişmedi.

### 2. Çizgi izleme: uzamsal geri besleme + gecikme öngörüsü
Sapma e, zamana göre değil gidilen yola göre söner: e″ + (2ζ/ℓ)e′ + e/ℓ² = 0. Bu yüzden hızdan bağımsızdır ve geri viteste işareti değişerek aynen çalışır. Direksiyon 0,25 s geç cevap verir; komut o kadar sonraki konuma göre hesaplanır.

| Yöntem | RMS sapma (m) | En çok (m) |
|---|---|---|
| Saf takip (pure pursuit) | 0,099 | 0,37 |
| Stanley | 0,399 | 1,43 |
| Uzamsal, öngörüsüz | 0,170 | 5,0 (bir koşuda çizgiden koptu) |
| **Uzamsal + öngörü** | **0,026** | **0,08** |

(Yanal ivme sınırı 1,4 m/s². 2,2'de sıralama aynı.) Kazanç katsayıları iki rakip için ayrıntılı ayarlanmadı; farkın bir kısmı bundan olabilir.

### 3. Yerel planlama: kafes, gerekince Hibrit A*
| Durum (20'şer) | Kafes doğru | Hibrit A* doğru | Kafes (ms) | Hibrit A* (ms) |
|---|---|---|---|---|
| Tek enkaz, geçilir | 20 | 20 | 17 | 184 |
| Çift enkaz, geçilir | 20 | 20 | 16 | 211 |
| Dar delik, geçilmez | 20 | 20 | 16 | 2 |
| Tam kapalı | 20 | 20 | 12 | 1 |

İkisi de doğru karar veriyor. Kafes on kat hızlı ve sürekli çalışabiliyor, Hibrit A* geri manevra yapabiliyor. Bu yüzden sürerken kafes, kamyon durup kalınca Hibrit A* kullanılıyor.

### 4. "Yol kapalı" kararı: planlayıcı bulamazsa
| Durum (20'şer) | Planlayıcıya göre doğru | Yalnız genişlik ölçümüne göre doğru |
|---|---|---|
| Geçilir (40) | 40 | 40 |
| Dar delik | 20 | 16 |
| Tam kapalı | 20 | 19 |

Genişlik ölçümü 40 kapalı yolun 5'inde yanıldı: iki yandaki boşluklar yan yana değilse kesitler tek tek geniş görünür. Karar planlayıcınındır, genişlik yalnız bildirimde yazar. Kapalı demeden önce 14 s beklenir, çünkü engel insan ya da araç olabilir.

### 5. Zemin ayırma: ışınsal yürüyüş
| Yokuş | Sabit 0,25 m eşiği: zemini engel sanma | Işınsal yürüyüş |
|---|---|---|
| %0 | %0,01 | %0,01 |
| %3 | %8,35 | %0,01 |
| %6 | %17,9 | %0,01 |

İki yöntem de engel noktalarının en az %99,7'sini buldu. Basit ortam düzdür, fark CARLA'da ve gerçek arazide önemlidir.

### 6. Engel belleği: biriken harita
Biriken harita ile her taramada sıfırlanan harita, 21 enkaz senaryosunun ikisinde de 21 / 21 geçti; belleksiz olan ortalama 10 s daha hızlıydı. **Bu senaryolarda belleğin faydası görülmedi.** Yine de biriken harita kullanılıyor: hareketliyi ayırmak (boş bilinen yerde beliren şey) ve lidarın görmediği tampon önü için gerekiyor. Bu gerekçe ölçülmedi.

### 7. Kapalı yoldan çıkış: geldiği izden geri
Dar sokakta U dönüşü yoktur. Seçenekler: (a) sokakta çok hamleli dönüş, (b) geldiği izden geri çıkıp kavşakta yeni yola girmek. (b) seçildi: iz zaten kamyonun geçtiği, boş olduğu bilinen yerdir. Geçilmiş bütün kavşaklar için "geri gidilen yol × 2,5 + yeni rota" hesaplanır, en ucuzu seçilir. Geride kavşak yoksa (ilk sokak) (a) Hibrit A* ile yapılır. (a) ile (b) sayıyla karşılaştırılmadı.

### 8. Hareketliler
Lidarın boş gördüğü yerde beliren küme izlenir, hızı kestirilir, önündeki 3 s'de geçeceği şerit dolu sayılır. Bu ek yapılmadan önce kamyon yayanın önüne kırıp geçmeye çalışıyordu.

## Geliştirirken bulunan önemli hatalar
| Belirti | Neden |
|---|---|
| 7 m/s'de çizgiden 1,5 m sapma | Gecikme öngörüsü tekerin gerçek açısı yerine son komutu kullanıyordu, komut sağa sola çırpınıyordu |
| Boş yolda "takıldım" | Lidar benzetimi alçak engelin arkasında sahte nokta üretiyordu |
| Geri viteste hızlanma | Fren komutunun yönü hızın işaretine bakmıyordu |
| Çekilen aracın yeri dolu kalıyordu | Lidar tampon önünü görmüyordu; dikey açı −30° yerine −55° yapıldı |

## Sınırlar
- Basit ortam düz zemindir; yağmur, karanlık, kaygan yol, teker çökmesi, asılı kablo yoktur. Enkaz dik duvarlı bloktur.
- Karşıdan gelen trafik yok. Yaya sabit hızla yürür ve duran kamyona çarpmaz.
- Yol genişliği doğru biliniyor sayılır. Uydu konumunun hatası beyaz gürültüdür; şehirde görülen uzun süreli kayma benzetilmedi.
- 0,25 m'den alçak engel zemin sayılır.

## İlk sınavdan sonraki değişiklikler (26 Aralık 2026)
Hepsi Kahramanmaraş ve CARLA geliştirme koşularında görülen hatalardan çıktı.

| Sorun | Nerede görüldü | Çözüm | Bakılan öbür yol |
|---|---|---|---|
| Hedefteki binanın önünde "takıldı" | Maraş M3 | Durulacak yerden ötesi engel sayılmaz | Hedefi geri çekmek: hedef kavşak değişirdi |
| Geri çıkıştan sonra dönüş sığmıyor, kamyon duruyor | Maraş | 6 ve 12 m daha geriden denenir; olmazsa kavşakta Hybrid A* manevrası | Yalnız daha geriden denemek: kısa sokakta yetmez |
| Enkazın dibinde hiçbir hareket kabul edilmiyor, açık yol "kapalı" sanılıyor | CARLA enkaz3 | Kamyon yaklaşmadan uzaklaşabilir (daireler ve ızgara boşluğu 0,1–0,2 m eksik gösterir). Kesitte yer varsa "kapalı" demeden önce bir kez 8 m geri çekilir | Payı küçültmek: her yerde daha yakın geçilirdi |
| Dar manevrada çizgiden 0,25 m kayıp enkaza değme | Maraş M2 | Direksiyon hedef açıya gelmeden ilerlemez; güvenlik denetimi kayma kadar ötelenmiş yola bakar | Payı büyütmek: dar yerde manevra bulunamazdı |
| Geri çıkış tıkanınca pes etme | Maraş M2 | İzin 2–24 m ilerisine ara manevra (en çok 3 kez) | Beklemek: engel sabitse işe yaramaz |

**Hız:** lidar benzetiminde her kenar için yalnız onun gördüğü açıdaki ışınlar hesaplanır. Eskisiyle 6 sahnede nokta nokta aynı çıktı; büyük haritada yaklaşık 2 kat hızlı. Kenar araması da 60 noktada eskisiyle aynı.

**Kahramanmaraş'ın birinci ölçümünden (kaldı) sonra:**

| Sorun | Nerede görüldü | Çözüm |
|---|---|---|
| 15 m'lik yolda yer varken "kapalı" | Maraş 1003 | Yanal kaçış yolun izin verdiği yere kadar (en çok 9 m); dar yolda yine ±3 m |
| Yüzlerce metre geri geri gitme | Maraş 1010 | Geri çıkış ile kavşakta dönüp düz sürme tek maliyet sırasında karşılaştırılır |
| Manevrada teker yol dışında, enkaza 1–2 cm | Maraş 1011, 1016 | Manevra önce 0,25 m payla aranır; yol kenarı da sürüş sırasında denetlenir |
| Son parçaya 0,75 m yandan başlayıp dışarı süzülme (CARLA'da çarpma) | CARLA kapali1003 | Ara manevra 0,25 m / 6° içinde bitmeli; 0,5 m kayınca durup yeniden planlama; o anki direksiyon açısıyla 1,8 m ilerisi denetlenir |
| Geri çıkış yarıda kalınca pes etme | Maraş M16 | Bulunduğu yerden yeni çıkış seçer (en çok 2 kez) |
| Zincirde hiç rota kalmaması | Maraş 1001, 1004 | Son çare: yalnız modelin kapattığı yollar 500 m cezayla denenir. Kamyonun gördüğü kapalı yol açılmaz. `dr`'nin kuralı değişmez; bu yalnız sürücünün kararıdır |

## CARLA bağlantısı
- Aynı `Surucu` sınıfı; yalnız kamyon ölçüleri ve lidar yerleri farklı. `agents` ve Traffic Manager yok.
- **Yol ağı:** CARLA'nın şerit noktalarından; düğüm, yolların uzantılarının kesiştiği yer (en küçük kareler). Uçların ortalaması T kavşakta düz yolu yana kırardı.
- **Lidar:** kabin üstünde tek lidar denendi; 33 bin noktanın 24 bini kendi gövdesine çarptı ve arka görünmedi. Önde ve arkada birer lidar seçildi.
- **Gaz ve fren:** hız hedefi + PI (`Pedal`). CARLA'nın hazır Ackermann denetleyicisi kullanılmadı.

## Bilinen sınırlar
- Basit ortamda lidar kamyonun kendi gövdesinden etkilenmez; CARLA'da etkilenir.
- Hareketlinin hızı sabit sayılır. Kamyon karşıdan gelen trafikle sınanmadı.
- Yol yüzeyi düz sayılır; çukur, çöken yol ve havada sarkan kablo yok.
- Gürültü modelleri varsayımdır, gerçek kamyonda ölçülmedi.

## Ortak düzen (26 Aralık 2026, dal `kamyon-ortak`)
Ayar `ortak.py`'dedir; eski ayar varsayılan olarak durur.

| Konu | Yapılan | Neden / ölçüm |
|---|---|---|
| 0,2 s saf gecikme | Komut kuyruğu. Sürücü yoldaki komutları bilir ve kamyonun 0,2 s sonraki yerine göre karar verir | Gecikme öngörülmezse direksiyon geç kalır |
| Dar geçit sınırı | 3,1 m çaplı dairenin sığmadığı yol yeri dolu sayılır; pay 0,10 m (`DAR_DUZELTME`) | **Sınır keskin değil:** aşağıdaki eğri. Olası neden 0,2 m'lik ızgara ve konum hatası; ayrıca sınanmadı |
| Engel yanında 10 km/sa | Plandaki noktanın 2 m yakınında yoldaki engel varsa hız düşer | Yol dışındaki duvar yavaşlatmaz |
| Son çare | Ayar, varsayılan KAPALI | Modelin kapattığı yola girmek insan kararı olmalı. Sayılar: `SONUCLAR.md` 10 |
| Kavşak yerleri | İlk kavşağın yeri her zaman 0 | Yerinde dönüşten sonra yollar yanlış adla bildiriliyordu (`ENGELLER.md`) |
| Yarım kalan yerinde dönüş | Aynı dönüş durulan yerden yeniden planlanır (en çok 2) | CARLA geliştirme `kapali_1`. Onarımın kendisi yalnız birim testiyle denendi: yeniden koşuda kamyon ona gerek kalmadan geçti |
| Uzun geri gidiş | 15 m'den uzun parçada 1,2 yerine 2 m/s | Geliştirme `kapali_17`'de süre doluyordu |
| CARLA senaryosu | Kamyon boyundan alçak dal sarkan yere enkaz konmaz | `ENGELLER.md`, CARLA enkaz 3 |

**Geçit eğrisi** (son kod, geliştirme tohumları, genişlik başına 8 koşu; toplamı 8 etmeyenler ne girip geçti ne kapalı dedi; çarpma yok):

| Kalan genişlik (m) | 2,9 | 3,0 | 3,1 | 3,2 | 3,3 | 3,4 |
|---|---|---|---|---|---|---|
| Girip geçti | 1 | 3 | 6 | 6 | 7 | 7 |
| Kapalı dedi | 6 | 4 | 1 | 0 | 0 | 0 |

Yani kamyon 3,1 m'den 10–20 cm dar yere bazen giriyor. Sınavdaki dar engeller en çok 2,71 m, geçilebilirler en az 3,42 m olduğu için sınav sonucu bu aralık hakkında bir şey söylemez.

**Bilinen açık sorun:** kavşağın içinde duran kamyon kapalı yolu komşu yolun adıyla bildirebiliyor (Kahramanmaraş 4016, 4017).
