# HOTOSM hazırlığı (2026-12-24)

Kaynak: [HOTOSM Turkey Destroyed Buildings](https://data.humdata.org/dataset/hotosm_tur_destroyed_buildings), 2023-05-22, ODbL. 3239 yıkık bina poligonu. Görüntü: Maxar açık kataloğu (CC BY-NC 4.0). Model çalıştırılmadı.
Betikler: `scripts/hotosm_hazirla.py`, `scripts/hotosm_sec.py`. Veri: `data/hotosm/` (git dışı, yaklaşık 0,6 GB).

## Sonuç: yalnız Nurdağı kullanılabilir

| Şehir | Poligon | İlk 10 günde Maxar | Durum |
|---|---|---|---|
| **Nurdağı** | 540 | 7 Şubat (6,0° ve 21,5°), 11 Şubat (30,2°) | **59 karo, 437 tekil yıkık bina** |
| Kırıkhan | 416 | yok; tek çekim 28 Şubat, 45,6–45,9° | kullanılamaz (22 gün sonra, 35°'den çok eğik) |
| Elbistan | 102 | hiçbir tarihte yok | kullanılamaz |

437 bina, ikinci eğitim için istenen 300 sınırının üstünde; ama hepsi tek şehirden.

## Nurdağı karoları

| Çekim | Tarih | Açı | Ham piksel | Seçilen karo |
|---|---|---|---|---|
| 1040010082698700 | 7 Şubat | 6,0° | 0,31 m | 5 (şehrin batı kenarı) |
| 1050050044DE7E00 | 7 Şubat | 21,5° | 0,47 m | 54 |
| 10300100E19A4400 | 11 Şubat | 30,2° | 0,61 m | 0 (poligonlar kayık) |

Karo 1024 × 1024 piksel, 0,305 m. Hücre başına en dik güvenilir çekim alındı.

**Etiket:** yıkık poligon = enkaz. İşaretsiz bina (Microsoft + OSM 2023-02-20 + bugünkü OSM birleşimi) ve 10 m çevresi = bilinmiyor. Her binadan ve poligondan en az 10 m uzaktaki zemin = enkaz değil.

## Kayma

- **Yöntem:** maske ±12 m kaydırılıp görüntü kenarlarıyla en iyi uyuştuğu yer bulundu. Bina haritası için tepe belirgin (z yaklaşık 6,7), yıkık poligonlar için zayıf (z yaklaşık 1,8).
- **7 Şubat, 21,5°:** Microsoft binaları görüntüde 4,6 m doğuda, 1,2 m güneyde. Karodan karoya aynı. Bunun bir kısmı çatının eğik bakışta kaymasıdır.
- **7 Şubat, yıkık poligonlar:** 1,8 m doğu, 0,9 m güney (zayıf ölçüm). Gözle, poligonlar enkazın üstünde. Düzeltme uygulanmadı.
- **11 Şubat:** poligonlar 4,9 m güney, 2,4 m batı; gözle de kayık. Kullanılmadı.
- **Atılanlar:** bina kayması çekimin ortancasından 3 m'den çok sapan ya da tepesi zayıf (z < 4) 26 karo-çekim. Kalan karolardan bazıları aynı hücreyi paylaştığı ya da büyük ölçüde bulut olduğu için 63'ten 59'a indi.
- **Not:** ilk koşuda kayma 1 piksel (0,3 m) fazla ölçülüyordu; test yakaladı, kod ve buradaki sayılar düzeltildi. Seçim ortancaya göre yapıldığı için değişmedi. `logs/hotosm_hazirla.out` ilk değerleri içerir.

## Sorunlar

1. **Bulut ve karanlık.** Nurdağı 7 Şubat'ta parçalı bulutlu, kalanı bulut gölgesinde. Bulutlar otomatik maskelendi; ince bulut yer yer kaldı. Karanlık karolar tek çarpanla aydınlatıldı (ortanca 1,48).
2. **Etiket gürültüsü.** Kırmızıyla işaretli bazı binaların çatısı yukarıdan sağlam görünüyor (kat çökmesi olabilir, yanlış işaret de olabilir). İşaretsiz bazı binalar da yıkık görünüyor; bu yüzden işaretsizler "bilinmiyor".
3. **Aynı çekim, doğrulama ile ortak.** İki 7 Şubat çekimi İslahiye doğrulamasında da kullanılıyor. Yer farklı ama ışık ve uydu aynı. HOTOSM ile eğitilen modelin İslahiye sonucu bu yüzden biraz iyimser olur.
4. **Kısayol riski.** Karolardaki tek "enkaz değil" örneği uzak zemin. Sağlam bina örneği yok; model işaretsiz binalara da enkaz diyebilir.

Kontrol resmi: `outputs/hotosm_kontrol.png`; Drive'da `hotosm_kontrol_2026-12-24.jpg` (PNG 7,5 MB olduğu için JPG). Yalnız Nurdağı'ndan 4 karo: kırmızı yıkık, camgöbeği işaretsiz bina, yeşil kayba giren zemin sınırı, pembe bulut.
