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
