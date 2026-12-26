# Gelişim döngüsü (Aşama 19)

Her tur: 300 yeni karışık senaryo (S1, S2, S3 100'er; hafif simülatör, 8 m kamyon, **gezen konum hatası** 0,6 m + 0,5° + %1 hız, düzeltme açık). En sık başarısızlık bulunur, tek düzeltme yapılır, **yeni** tohumlarla ölçülür. İyileştiyse kalır, kötüleştiyse geri alınır. Karşılaştırma için eski ve yeni sürüm aynı yeni tohumlarda koşulur.

| Tur | Tohum | Önce | En sık başarısızlık | Düzeltme | Sonra (yeni tohum) | Karar |
|---|---|---|---|---|---|---|
| 0 | 30000–30099 | – | yoldan 0,50–0,54 m taşma (11 başarısızlığın 11'i; sınır 0,50) | – | **289/300** (%96,3), çarpma 0 | başlangıç |
| 1 | 30000–30099 | 289/300 | aynı | `kose_pay`: köşeyi planda 15 cm daha içeriden geç | 290/300, çarpma 0 | kazanç yok, KAPALI kaldı |
| 2 | 30000–30099 | 289/300 | taşma anında plan değil takip ayrılıyor: konum dönüşün ortasında düzelince plan kayıyor | `kose_yeniden`: ayrılma 12 cm'yi geçince köşeyi bulunduğu yerden yeniden planla | 291/300, çarpma 0 | +2, rastlantı olabilir (aralıklar örtüşüyor); KAPALI kaldı |
| 3 | 30000–30099 | 289/300 | boyuna konum köşeye girene kadar 1 m yanlış kalabiliyor | `kose_ogren`: köşe yuvarlaklığını da kestir (+ tur 2) | 289/300, çarpma 0 | kazanç yok, KAPALI kaldı |

**Durduruldu:** art arda 3 denemede kazanç yok (plandaki kural). Üç deneme de önce aynı tohumlarda ölçüldü; kazanç görülmediği için yeni tohumlara geçilmedi.

**Teşhis (döngüden sonra, aynı 300 senaryo):** kaldırım haritayla birebir aynı olsaydı 296/300 olurdu. Yani 11 başarısızlığın yaklaşık 7'si, gerçek kaldırımın haritadan 15 cm (std) sapmasından geliyor: kamyon gerçek kaldırıma göre doğru, hakemin kullandığı harita kenarına göre taşmış sayılıyor. Bunu düzeltmek için daha doğru harita gerekir.
