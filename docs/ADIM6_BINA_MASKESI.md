# Adım 6: gerçek bina haritasıyla maskeleme (eğitim yok)

## 0) Ölçümden önce yazılan kurallar (2026-12-23, ölçüm yapılmadan; sonradan değiştirilmedi)

**Soru:** Tek görüntülü modellerin tahmini, gerçek hayatta bulunabilen bir bina haritasıyla maskelenirse
İslahiye'de BRIGHT maskesiyle elde edilen 0,38–0,51'in ne kadarı kalır?

**Veri:** yalnız İslahiye (125 karo, 3 Maxar sahnesi). Kahramanmaraş, KATE test, `negatif_kontrol.py`,
`inputs/` kullanılmaz. Eğitim yok. Varsayılan model değişmez.

**Modeller:** `post_best`, `bright_post_seed1`, `bright_post_uzun_seed2`, `bright_post_seed3`.

**Maskeler:** maskesiz; `osm_20230205`, `osm_20230220`, `osm_bugun`, `ms` (Microsoft); `bright` (üst sınır).
Her maske için pay 0, 3, 5 m. Maske dışında olasılık 0 yapılır; Dice'ın tanımı değişmez (maske dışında
kalan enkaz pikselleri kaçırılmış sayılır).

**Ölçüler:** piksel Dice/P/R @0,5; sahne dışı Dice; bina düzeyi P/R (`dr.teshis` ile aynı tanım, bina = BRIGHT
bileşeni, ortalama p > eşik).

**Sahne dışı seçim:** bir sahnede (harita, pay, eşik) Dice'ı en yüksek olan seçilir, diğer iki sahnenin
birleşiminde ölçülür. Üç sahne sırayla seçim sahnesi olur, üç değerin ortalaması "sahne dışı Dice ortalaması".
Harita seçimi yalnız BRIGHT dışı dört harita arasında yapılır. Eşikler 0,10–0,95 (0,05 adım).

**Ölçüt (karar sayısı):** model de seçim sahnesinde seçilir (4 model × 4 harita × 3 pay × 18 eşik), yani
hiçbir seçim ölçüm sahnelerine bakmaz. Bu sahne dışı Dice ortalaması **≥ 0,25 → "maske yeterli"**,
**< 0,25 → "maske yetersiz"**. Ayrıca her model ve her harita için (o harita sabit tutularak) aynı ölçü
raporlanır; bunlar ölçütü değiştirmez, yalnız açıklar.

**Harita karşılaştırması:** BRIGHT binası (etiket > 0 bileşeni, alanının en az yarısı Maxar'da) haritada
"var" sayılır eğer piksellerinin en az %30'u harita maskesinin içindeyse (pay 0; ayrıca pay 3 m ile).
Kayma: (a) karo başına BRIGHT ve harita maskelerinin çapraz korelasyonuyla bulunan sistematik kayma (±40 px,
en az 2000 bina pikseli olan karolar), (b) bina başına, en çok örtüşen harita poligonunun ağırlık merkezine
uzaklık.
