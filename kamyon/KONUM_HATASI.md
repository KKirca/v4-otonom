# Konum hatası

Ortak sınavlarda kamyona gerçek yeri değil, bozulmuş yeri verilir. Hakem gerçek yeri kullanır. Hata **tohumdan** üretilir: aynı senaryoda üç beyin de aynı hatayı görür. Kod: `ortak/cekirdek.py`, `KonumHatasi`.

| Tür | Ne |
|---|---|
| `beyaz` | Her okumada bağımsız, eksen başına 0,3 m (standart sapma) |
| `gezen` | Yavaş kayan hata: eksen başına 0,6 m, 30 saniyelik hafıza. Toplam kayma ortalama yaklaşık 0,75 m, bazen 2 m'yi geçer |

Konum 0,1 saniyede bir okunur. `gezen` için: `d(t+0,1) = k·d(t) + √(1−k²)·0,6·N(0,1)`, `k = e^(−0,1/30)`.

İki türde de ayrıca (koşu boyunca sabit): yön hatası +0,5° ya da −0,5°; dönme hızı ölçümünde N(0; 0,05°/sn) kayma. Ölçüm gürültüsü: hız %1, dönme hızı 0,15°/sn. Kamyon başlangıç yerini, dururken yapılan 10 okumanın ortalaması olarak bilir.

**Değerler**
- Koşu başına (başlangıç kayması, yön hatası, ilk 120 saniyenin ortalama ve en büyük kayması): `sonuclar/tur4b/konum_hatasi.csv` ve `sonuclar/tur4/konum_hatasi.csv` (bu turun ikinci ve ilk sınavı), `sonuclar/tur3/konum_hatasi.csv` (üçüncü turun son sınavı).
- Bir koşunun bütün dizisi: `./py -m ortak.konum_degerleri dizi 60005 gezen 300` (tohum, tür, saniye).

Tohum, senaryo adındaki sayıdır (`K60005-tek` → 60005). CARLA sınavlarında hata farklıdır: yolculuk boyunca sabit 0,6 m, yönü tohumdan (`araclar/konum_hatasi.py`, `Sabit`).
