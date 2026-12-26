# İkinci turun ölçütleri

Her bölüm, o aşamanın kodu/sınavı koşulmadan ÖNCE yazılıp commit edilir. Sonuç görülünce gevşetilmez. Geliştirme tohumları 0–99. Her sınav en çok 3 kez.

## Aşama 10 — Sağlamlık (sınav tohumları 20000–20999; 2. ve 3. sınav gerekirse 21000+, 22000+)

| Ölçüm | Senaryo | Ölçüt |
|---|---|---|
| S1, S2, S3 hafif, yeni ayar (`TUR2`) | 500'er | her biri varış en az %98; çarpma 0 |
| Aynısı, gezen konum hatası (0,6 m + 0,5° + %1 hız) ve düzeltme açık | 100'er | ölçüt yok, yazılır |
| Bozma: lidar noktalarının %30'u kayıp / 1 sn hiç tarama yok / gürültü 3 katı / gecikme 0,4 sn / fren %40 zayıf | 50'şer (S1, S2, S3 karışık) | ölçüt yok, yazılır; çarpma ayrıca sayılır |
| Lidar kalıcı kesilince | 10 | kamyon durur, 10/10; çarpma 0 |

- Senaryolar ilk tur ayarıyla üretilir; yeni özellikler hangi senaryonun sorulduğunu değiştiremez.
- Güven aralığı: Wilson, %95. 0 çarpma için üst sınır 3/n ("hiç çarpmaz" denmez).
- Yeni özelliklerin hepsi kapalıyken ilk turun sınav yolculukları birebir aynı çıkmalı (`tests/test_konum.py`).

## Aşama 12 — Yanılan uyduyla rota (sınav tohumları 23000–23199; geliştirme 0–99)

**Dünya modeli (gerçek hasar haritası DEĞİL, ölçülmüş oranlara göre üretilen rastgele dünyalar).** Kahramanmaraş 1 km karesi, OSM bina izleri (2023-04-01 tarihli; depremden sonra eski görüntülerden çizilmiş), ortalama 60 yıkık bina (islahiye merkezinde ölçülen sayı), yıkım kümeli.

| Oran takımı | İşaretlerin gerçekten yıkık olanı | Yıkıkların bulunanı | Kaynak |
|---|---|---|---|
| Maraş | %47 | %65 | `ACIKLAMA_ADIM_6E.md` (%45–49, %64–69) |
| İslahiye | %76 | %46 | `model_esik.md`, `islahiye_hata.md` (37/49, 37/81) |

Yıkık bina, S7'nin "kapalı" dediği yolu %50 (18/36), "belirsiz" dediği yolu %9 (2/22) olasılıkla gerçekten kapatır (`YOL_KAPATMA.md` Bölüm 10).

**Yöntemler (aynı dünya, aynı A–B, 200 yolculuk × 2 oran takımı):** (a) uydu yok, (b) S7, (c) olasılıklı [iki seçenek: c1 beklenen maliyet, c2 benzetimle seçme; hangisinin ana yöntem olacağı YALNIZ geliştirme tohumlarında seçilir], (d) gerçeği bilen.

**Ölçüler:** varış oranı; süre (ortalama, ortanca, en kötü %10'un ortalaması; varamayan yolculuk 1800 sn sayılır); çıkmaza giriş sayısı. Farklar eşleştirilmiş, önyükleme %95 aralığı.

**Bitti sayılır:** tablo yazıldı. **Asıl soru (önceden):** c, b'den ortalama sürede iyi mi ve c, a'dan iyi mi? "Evet" ancak aralık 0'ı içermezse. Yeni yöntem ancak iki oran takımında da b'den kötü değilse ve en az birinde açıkça iyiyse varsayılan olur.

**Ek:** (1) uydu doğruluğu 0'dan 1'e değişirken b ve c'nin a'ya göre kazancı (her noktada 200 yolculuk, tohum 23200+); (2) kamyonun sandığı oranlar yanlışken (Maraş dünyasında İslahiye oranları ve tersi) c'nin sonucu; (3) en az 40 yolculuk hafif simülatörde tam sürüşle, graf benzetimiyle süre farkı yazılır; (4) 3 yolculuk CARLA Maraş'ta.

**Ek (sınavdan önce, geliştirmede görülünce eklendi):** S7 bu 1 km'lik karede yolculukların yarısından çoğunu "yol yok" ile bitiriyor. Kıyas haksız olmasın diye beşinci yöntem eklendi: **(b2) S7, ama hiç yol kalmazsa işaretleri bırak.** Asıl soru artık b2'ye karşı sorulur: "c, b2'den ve a'dan iyi mi?"

**Seçim (yalnız geliştirme tohumları 0–59):** c1 ile c2 eş (a'ya göre −21/−30 ve −29/−18 sn). Ana yöntem **c1, katsayı 0,7**: daha basit ve hızlı. c2 de sınav tablosunda yazılır.

## Aşama 13 — Bildirimin değeri (sınav tohumları 24000–24049: 50 gün; geliştirme 0–19)

Bir gün = Aşama 12'nin bir dünyası (Maraş oranları) + art arda 5 sefer (farklı A–B). Aynı günler, aynı A–B'ler iki grupta: **paylaşan** (sonraki sefer, öncekilerin kapalı gördüğü VE sorunsuz geçtiği yerleri bilir) ve **paylaşmayan** (her sefer sıfırdan başlar; kendi yolunda yine yeni rota alır). İki grup da Aşama 12'nin c1 yöntemini kullanır. Ek satır: uydu hiç yokken aynı karşılaştırma. Aynı anda birden çok kamyon yok.

**Ölçü:** sefer sırasına göre kazanılan süre ve önlenen çıkmaz (eşleştirilmiş, %95 aralık). **Bitti sayılır:** tablo yazıldı. **Beklenti (önceden):** 1. seferde fark 0 (tanım gereği); 2.–5. seferde kazanç var mı? "Var" ancak aralık 0'ı içermezse.

## Aşama 14 — Gerçekçi Kahramanmaraş (CARLA; sınav tohumları 25000+)

Sahne: OSM bina izlerinden ayakta binalar (kat sayısı ve görünüş **görsel varsayım**), işaretli/yıkık binalar enkaz yığını, düz zemin, kaldırım kenarı. Binaların yeri OSM 2023-04-01'den (depremden sonra çizilmiş izler); yalnız 143 bina 2023-02-05 haritasında vardı.

**Bitti sayılır:** (1) binalar ve zemin var, ekran görüntüsüyle; (2) lidar açıkken en az 15 kare/sn; (3) Maraş yolculukları yeniden: en az 12, çarpma 0, en az 11'i vardı (TUR2 ayarı, 0,6 m sabit konum kayması + düzeltme açık; kaldırımla). Kaldırım olmadan düzeltme çalışmıyorsa açıkça yazılır.

## Aşama 15 — Canlı panel

**Bitti sayılır:** `bash goster.sh panel` tek komutla açar; yalnız 127.0.0.1; sayfada dışarıdan (http/https) hiçbir kaynak yok; üç örnek kayıt sonuna kadar oynuyor; bunların otomatik testi geçiyor; ekran görüntüsüne bakan biri durumu tek cümleden anlıyor (gözle kontrol edilir).

## Aşama 11 — Gerçek boy kamyon (CARLA; sınav tohumları 26000+)

`vehicle.carlamotors.european_hgv` (ölçülen boy ve en, dönüş yasakları ve gereken boşluk kendi ölçüsünden). TUR2 ayarı, 0,6 m sabit konum kayması + düzeltme açık. **Ölçüt:** S1 en az 9/10, S2 en az 8/10, S3 en az 4/5, çarpma 0. Geçmezse nedeni ve dar sokak haritası yazılır; dar sokak haritası geçse de yapılır.

## Aşama 16 — İnsan ve hareketli araç (CARLA; sınav tohumları 27000–27019; geliştirme 0–19)

20 senaryo, 4 türden 5'er: (1) yola çıkan yaya, (2) yol kenarında bekleyen insanlar + sonra biri geçiyor, (3) karşıdan gelen araç, (4) yola geri geri çıkan araç (durup sonra çekiliyor). Yalnız CARLA'nın yaya modelleri. Beyin türü ve yerini bilmez; yalnız lidar noktaları ve noktaların yüksekliği.

**Ölçüt:** çarpma 0 (fiziksel olarak durulabilecek olanlarda); en az 16/20 vardı; insan yüzünden "yol kapalı" bildirimi 0.
**Durulamaz sayılan:** yaya kamyonun yoluna girdiği anda kalan mesafe, o hızda 0,5 sn tepki + 4 m/sn² frenle durma mesafesinden kısaysa. Ayrı sayılır, ölçüte girmez, raporda yazılır.

## Aşama 17 — Alçak enkaz (CARLA; sınav tohumları 28000+; geliştirme 0–19)

Yol düzeyi lidarın ham noktalarından düzlem olarak kestirilir; yolun içinde 10–30 cm yükselen küme "alçak engel" sayılır. 10 cm altı üstünden geçilebilir.
**Ölçüt:** (1) 15–30 cm yüksekliğinde, şeridin ortasına konmuş 10 engelin en az 9'u görüldü VE üstünden geçilmedi; (2) engelsiz en az 2 km sürüşte alçak engel yanlış alarmı 0.
**Yazılır, ölçüt değil:** 10 cm'lik parçalarda ne olduğu; ilk görülme uzaklığı yüksekliğe göre. Kaldırım engel sayılırsa yanlış alarmdır. Çukur: CARLA yol yüzeyi delinemiyorsa yapılmaz, yazılır.

## Aşama 18 — Fikir laboratuvarı (graf benzetimi; sınav tohumları 29000+; geliştirme 0–59)

Dünyalar Aşama 12'nin (Maraş oranları), yöntem c1.
1. **Yan sokağı görmek.** Hipotez: 25 m'ye kadar ve düz görüş varken yan sokaktaki enkazı görmek, yolculuğu kısaltır. Ölçüt: 200 yolculukta ortalama süre farkının %95 aralığı 0'ın altında. (Görüş: kamyonun yolu ile yer arasında bina yok.)
2. **Varış aralığı.** Hipotez: yola çıkarken 60 benzetimden çıkan %10–%90 aralığı, gerçek sürenin %80'ini içerir. Ölçüt: 200 yolculukta kapsama %73–%87 arasında ve aralık genişliği yazılır.
3. **Ekip sıralaması.** Hipotez: benzetimle seçilen 3 yeri açmak, rastgele 3 kapalı yeri açmaktan ve "en çok kullanılan cadde üstündeki" 3 yeri açmaktan daha çok süre kazandırır. Ekip yalnız kamyonların bildirdiklerini ve uydu bilgisini kullanır. Ölçüt: 40 günde, seçilen 3 yerin sonraki 20 yolculuğa kazandırdığı süre, rastgeleye göre %95 aralığı 0'ın üstünde.

**Aşama 18, fikir 1 — ikinci sınav (denetimden sonra, ölçümden önce yazıldı):** birinci sınavda benim kodumda bir adım eksikti (başlangıcın 60 m gerisine çıkma); bu yüzden bir yolculuk yarım kaldı. Düzeltildi. Aynı ölçüt, yeni tohumlar 29300–29499.

**Aşama 12, ek duyarlılık (denetçinin önerisi; ölçüt değil):** yıkık binanın yolu kapatma oranı (pi = %50, yalnız 36 yoldan) yanlışsa ne olur? pi = %25, %50, %75; tohum 23000–23199.

**Aşama 17, ikinci sınav:** birinci sınavda boş yolda yanlış alarm çıktı (karşı kaldırım). Kaldırım ayrımı eklendi. Aynı ölçüt, yeni tohumlar: engel 28400–28409, boş yol 28600–28607, 10 cm 28500–28504.

**Aşama 9, son sürüm doğrulaması (3. ve son sınav; kod Aşama 14'te değiştiği için):** aynı ölçüt, tohum 4000–4019, düzeltme açık ve kapalı.

**Aşama 16+17 birlikte (video çekiminde bulunan hatadan sonra; ölçümden önce yazıldı):** iki özellik birlikte açıkken (TUR4) insan ve araç senaryoları yeniden: tohum 27100–27119, Aşama 16'nın ölçütü aynen. Alçak enkaz: yeni tohum 28700–28709, 9/10.
