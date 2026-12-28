# Üçüncü tur raporu

26 Aralık 2026. Hepsi **simülasyondadır**; gerçek araçta ve gerçek hasar haritasında denenmedi. Ölçütler ölçümden önce yazıldı: [OLCUTLER3.md](OLCUTLER3.md).

> **Düzeltme (27 Aralık 2026, tur 5).** Bu sınavlarda iki sürücünün algılayıcıları **aynı değildi**: lidar, hız, dönme hızı, yön ve konum ikisine de verildi, ama **kaldırım noktalarını yalnız bizim beyin aldı** (`ortak/bizim.py`). Kuzey'in sürücüsüne verilmedi. 0,6 m konum hatasındaki fark bu yüzden yalnız "sürücü farkı" değildir. Ayrıca hafif simülatörün bağlantısı bizim beyne **alçak noktaları vermiyordu**: 30 cm'den alçak cisim, yani **yatan insan, bu sınavlarda beynimize görünmüyordu**. Sınavlarda yatan insan da yoktu; "çarpma 0" sonucu yatan insan için bir şey söylemez. Ayrıntı: [RAPOR5.md](RAPOR5.md).

## 1. Kısaca

1. **Uydu kazancı küçüldü.** İkinci turda 34 saniye demiştik. Doğru hesapta uydusuz sürüşe göre 8–39 saniye ve çoğu durumda kesin değil. Rastgele üretilen dünyalarda S7 kuralına göre 13–46 saniye iyiydi. **Gerçek yıkık binalarla (dördüncü tur) bu kazanç görülmedi:** ne uydusuz sürüşe ne S7'ye göre kesin kazanç var, oran %30 iken kesin kayıp var.
2. **İki sistemi aynı hakemle yarıştırdık.** Küçük konum hatasında başa başlar (113 ve 117 / 120). Büyük hatada bizimki daha iyi (111 ve 84 / 120). Hiçbir koşuda çarpma yok.
3. **İyi parçaları birleştirdik.** Hiç görülmemiş 240 koşuda birleşik beyin 239, eski beynimiz 222, Kuzey'in sistemi 201 temiz varış yaptı. Çarpma yok.
4. **Kuzey'den gelen parçalar gerçek açıklarımızı kapattı:** ilk sokak kapalıyken dönebilmek, geçici engele "kapalı" dememek, yokuşta yolu engel sanmamak.
5. **Büyük kamyon** Kahramanmaraş merkezinde yolların %6'sı yerine, manevrayla %32'sine girip çıkabiliyor.

## 2. "34 saniye" neden küçüldü?

**Sorun.** Kamyon, yıkık bir binanın yolu %50 kapattığını sanıyordu. İki hata vardı:
1. **Payda eksikti.** S7'nin kapattığı 81 yol parçasında 18 kapalı, 18 açık, 23 "kısmen" (araç geçebilir) ve 22 "kararsız" var. %50, yalnız 18/36'ydı. Kısmenler geçilir sayılırsa 18/59 = %31, hepsi kapalıysa 41/59 = %69.
2. **Zar yanlış yere atılıyordu.** Etiketler "bu yol kapalı mı?" diye verilmişti, benzetim ise her yıkık bina için ayrı zar atıyordu. Birkaç yıkığa komşu yol fazla kapanıyordu.

**Düzeltme.** Zar artık yol başına bir kez atılıyor (en çok 100 m'lik parça, etiketlerle aynı ölçü). Kamyonun inancı da aynı kuralla güncelleniyor.

**Etkisi** (aynı 400 yolculuk, oran %50; yeni yöntem − uydusuz, sn):

| İşaret oranları | Zar bina başına (eski) | Zar yol başına (doğru) |
|---|---|---|
| Kahramanmaraş | −28 (−39 … −18) | **−2 (−16 … +12)** |
| İslahiye | −20 (−34 … −7) | **−8 (−20 … +5)** |

Yani ikinci turda bildirdiğimiz kazancın çoğu benzetim hatasındandı.

### Oran bilinmiyorsa? (%30–%70, her satır 200 yeni yolculuk)

**Kahramanmaraş işaret oranları** (süre sn; fark = yeni yöntem − rakip, %95 aralık)

| Gerçek oran | Uydu yok | S7 yedekli | Yeni yöntem (doğru bilir) | Gerçeği bilen | Uydusuza göre fark | S7 yedekliye göre fark | Vardı (yeni) |
|---|---|---|---|---|---|---|---|
| %30 | 245 | 258 | 237 | 194 | -8 (-29 … +8) | -22 (-39 … -5) | 200/200 |
| %40 | 255 | 266 | 241 | 192 | -14 (-37 … +4) | -24 (-41 … -8) | 200/200 |
| %50 | 282 | 305 | 273 | 196 | -9 (-28 … +10) | -33 (-55 … -13) | 200/200 |
| %60 | 285 | 313 | 267 | 193 | -18 (-37 … -0) **kesin** | -46 (-74 … -22) | 200/200 |
| %70 | 299 | 295 | 282 | 188 | -16 (-38 … +7) | -13 (-35 … +9) | 200/200 |

**İslahiye işaret oranları**

| Gerçek oran | Uydu yok | S7 yedekli | Yeni yöntem (doğru bilir) | Gerçeği bilen | Uydusuza göre fark | S7 yedekliye göre fark | Vardı (yeni) |
|---|---|---|---|---|---|---|---|
| %30 | 245 | 261 | 237 | 194 | -8 (-28 … +7) | -24 (-49 … -5) | 200/200 |
| %40 | 255 | 272 | 240 | 192 | -15 (-37 … +1) | -32 (-57 … -12) | 200/200 |
| %50 | 282 | 298 | 267 | 196 | -15 (-32 … +2) | -31 (-50 … -15) | 200/200 |
| %60 | 285 | 289 | 264 | 193 | -21 (-40 … -1) **kesin** | -25 (-43 … -8) | 200/200 |
| %70 | 299 | 282 | 260 | 188 | -39 (-58 … -22) **kesin** | -22 (-40 … -6) | 200/200 |

**Kazanç hangi orandan sonra kesinleşiyor?**
- **Uydusuz sürüşe göre:** İslahiye oranlarıyla %60 ve üstünde. Kahramanmaraş oranlarıyla taranan aralıkta **kesinleşmiyor**: %60'ta sınırda kesin, %70'te yine değil.
- **Bugünkü kurala (yedekli S7) göre:** bu rastgele dünyalarda on ölçümün dokuzunda kesin (gerçek yıkıklarla tekrarlanmadı, aşağıda). Uyduyu "işaretliyse kapat" diye kullanmak, on ölçümün sekizinde ortalamada uydusuz sürmekten bile yavaş.
- Ortanca fark her durumda 0. Yolculukların %27–48'inde iki yöntem aynı süreyi alıyor, kalanı iki yöne dağılıyor; ortalama kazanç az sayıda uzun yolculuktan geliyor.

**Kamyon oranı yanlış bilirse** (uydusuza göre fark; satır gerçek, sütun kamyonun sandığı):

Kahramanmaraş:

| Gerçek \ kamyonun sandığı | %30 | %40 | %50 | %60 | %70 |
|---|---|---|---|---|---|
| %30 | -8 (-29 … +8) | -2 (-24 … +14) | +3 (-19 … +21) | +2 (-20 … +20) | +4 (-19 … +22) |
| %40 | -18 (-41 … -0) | -14 (-37 … +4) | -9 (-32 … +11) | -7 (-31 … +14) | +0 (-27 … +26) |
| %50 | -13 (-30 … +3) | -11 (-29 … +7) | -9 (-28 … +10) | -12 (-30 … +6) | -4 (-26 … +20) |
| %60 | -19 (-35 … -4) | -21 (-38 … -6) | -19 (-37 … -1) | -18 (-37 … -0) | -11 (-32 … +12) |
| %70 | -20 (-38 … -5) | -24 (-41 … -10) | -26 (-44 … -10) | -24 (-43 … -7) | -16 (-38 … +7) |

İslahiye:

| Gerçek \ kamyonun sandığı | %30 | %40 | %50 | %60 | %70 |
|---|---|---|---|---|---|
| %30 | -8 (-28 … +7) | -8 (-28 … +7) | -5 (-26 … +10) | -2 (-24 … +15) | -0 (-22 … +17) |
| %40 | -18 (-40 … -3) | -15 (-37 … +1) | -13 (-35 … +3) | -11 (-33 … +7) | -9 (-31 … +9) |
| %50 | -16 (-32 … -0) | -15 (-31 … +1) | -15 (-32 … +2) | -10 (-29 … +10) | -7 (-27 … +13) |
| %60 | -27 (-43 … -14) | -26 (-42 … -11) | -26 (-43 … -10) | -21 (-40 … -1) | -21 (-41 … -2) |
| %70 | -34 (-51 … -19) | -36 (-54 … -21) | -38 (-57 … -22) | -37 (-56 … -21) | -39 (-58 … -22) |

50 birleşimin hiçbirinde kesin bir kayıp yok. Oranı düşük sanmak, yüksek sanmaktan genelde daha zararsız.

### Gerçek yıkık binalarla sınama (dördüncü turda eklendi, bir kez koşuldu)

Yukarıdaki dünyalar rastgele üretilmişti. Burada yıkık binalar **gerçek** (Kahramanmaraş, 117 parçanın harita içindeki 74'ü) ve işaretler hasar modelinin **gerçek** işaretleri (85). Yıkık binanın yolu kapatıp kapatmadığı hâlâ varsayım. Her satır 200 yolculuk, süre saniye.

| Kapanma oranı (varsayım) | Uydu yok | S7 yedekli | Yeni yöntem | Gerçeği bilen | Yeni − uydusuz (%95) | Yeni − S7 yedekli (%95) |
|---|---|---|---|---|---|---|
| %30 | 217 | 234 | 230 | 185 | **+13 (+4 … +22), kesin kayıp** | −4 (−12 … +4) |
| %40 | 235 | 239 | 243 | 185 | +8 (−5 … +21) | +5 (−3 … +12) |
| %50 | 248 | 251 | 251 | 186 | +3 (−13 … +19) | −0 (−10 … +9) |
| %60 | 246 | 241 | 240 | 181 | −6 (−24 … +10) | −1 (−11 … +9) |
| %70 | 252 | 242 | 238 | 181 | −14 (−32 … +3) | −4 (−14 … +5) |

**Sonuç: gerçek hasarla yeni yöntemin kazancı görülmedi.** Ne uydusuz sürüşe ne de S7'ye göre kesin bir kazanç var. Oran %30 iken yeni yöntem uydusuz sürüşten kesin olarak yavaş. Rastgele dünyalardaki "S7'den kesin iyi" sonucu burada tekrarlanmadı. Bütün yolculuklar vardı (1000/1000).

- **Olası neden (sınanmadı):** Kamyon, modelin yıkıkların %65'ini bulduğunu sanıyor (önceden yazılı oran). Bu haritada bina sayısıyla %42'sini buldu (121 yıkık binanın 51'i işaretli); işaretlerin %51'i doğruydu (yazılı oran %47). Uydunun bilmediği yıkık çok olunca, uydudan kaçınmak kamyonu bazen boşuna dolaştırıyor.
- **Eşleştirme:** 74 yıkık parçanın 16'sının ve 85 işaretin 6'sının OSM'de binası yoktu; kendi çizgileriyle eklendi. Bir parça birden çok bitişik binaya düşebildiği için 74 parça 121 bina oldu.
- **Sınır: tek şehir, tek deprem, tek uydu görüntüsü.** Aralıklar yalnız yolculukların ve zarın rastlantısını kapsar, başka bir şehirde ne olacağını söylemez.

Sonuca bakıp hiçbir ayar değiştirilmedi. Kayıt: `sonuclar/gercek_yaris.csv`, `gercek_yaris_eslesme.csv`. İslahiye etiketleriyle sınama önerimizi geri aldık: oran zaten o etiketlerden geldi, sınav kendini doğrulardı.

## 3. Ortak sınav: iki sistem, aynı hakem

Bizim 60 ve Kuzey'in yeni 60 senaryosu, aynı kamyon (8,0 × 2,5 m, dingil 4,5 m), aynı hakem. Lidar, hız, yön ve konum aynı; **kaldırım noktalarını yalnız bizim beyin alıyor** (27 Aralık'ta düzeltildi). "Temiz" = vardı, çarpmadı, teker sınırı aşmadı, geçilebilir yola "kapalı" demedi.

| Senaryolar | Konum hatası | Beyin | Vardı | Çarptı | Teker >0,30 | Teker >0,50 | Yanlış "kapalı" | **Temiz ≤0,30** | Temiz ≤0,50 | Çeviri yüzünden kalan | Ortak süre (sn) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| bizim 60 | 0,3 m beyaz | Bizim (eski) | 59/60 | 0 | 0 | 0 | 0 | **59** | 59 | 1 | 84 |
| bizim 60 | 0,3 m beyaz | Kuzey'in | 57/60 | 0 | 0 | 0 | 1 | **57** | 57 | 2 | 92 |
| bizim 60 | 0,6 m gezen | Bizim (eski) | 59/60 | 0 | 1 | 1 | 1 | **58** | 58 | 1 | 85 |
| bizim 60 | 0,6 m gezen | Kuzey'in | 55/60 | 0 | 21 | 12 | 1 | **36** | 43 | 2 | 103 |
| Kuzey'in 60 | 0,3 m beyaz | Bizim (eski) | 56/60 | 0 | 0 | 0 | 2 | **54** | 54 | 0 | 108 |
| Kuzey'in 60 | 0,3 m beyaz | Kuzey'in | 60/60 | 0 | 0 | 0 | 0 | **60** | 60 | 0 | 114 |
| Kuzey'in 60 | 0,6 m gezen | Bizim (eski) | 56/60 | 0 | 1 | 0 | 2 | **53** | 54 | 0 | 107 |
| Kuzey'in 60 | 0,6 m gezen | Kuzey'in | 58/60 | 0 | 10 | 7 | 0 | **48** | 51 | 0 | 123 |

| Beyin | Temiz ≤0,30 (%95 aralık) | Temiz ≤0,50 | Çarptı | Çeviri çıkarılınca temiz ≤0,30 |
|---|---|---|---|---|
| Bizim (eski) | 224/240 = %93.3 (%89.4–95.9) | 225/240 | 0 | 224/238 = %94.1 (%90.4–96.5) |
| Kuzey'in | 201/240 = %83.8 (%78.6–87.9) | 211/240 | 0 | 201/236 = %85.2 (%80.1–89.1) |

Hepsinin vardığı yolculuklarda süre farkı (sn, %95 aralık):
- Kuzey'in − Bizim (eski): +12 (+7 … +17), n=222

**Nasıl okumalı?**
- Herkes kendi senaryolarında biraz daha iyi. İki takımı birlikte vermemizin nedeni bu.
- Küçük konum hatasında (0,3 m) iki sistem **başa baş**: biz 113/120, Kuzey 117/120.
- Büyük, gezen hatada (0,6 m) biz 111/120, Kuzey 84/120. Bizim beyin konumunu kaldırımdan düzeltiyor. Kaldırım noktalarını yalnız bizim beyin aldı; Kuzey'in sürücüsüne verilmedi (burada önce "iki beyne de verildi" yazıyordu, yanlıştı). Onun sistemi bu hata için tasarlanmamıştı (`TASARIM.md` bunu sınır olarak yazıyor).
- Bizim kaldığımız yerler: ilk sokak kapalıyken dönememek (8 koşu), geçici engele erken "kapalı" demek (4 koşu), tekerin köşede taşması (2 koşu; birinde 1,02 m).
- **Çeviri yüzünden kalan** 6 koşu üç senaryodan geliyor. Haritanın çevirisi doğruydu. S1_31017'de ortak kamyonun kuyruğu bizim eski kamyondan 10 cm uzun, dönüş sığmadı. S2_31007 ve S3_31013'te rota 144°'lik bir dönüş istiyor, Kuzey'in sürücüsü 118°'den keskin dönüşü almıyor.

## 4. Birleşik beyin

Hangi parça kimden, neden: [BIRLESIM.md](BIRLESIM.md). Kuzey'den: ileri-geri manevra, yokuşta zemin ayırma, kapalı demeden 14 saniye bekleme. Bizden: konum düzeltme, harita, rota, geçiş planı, hareketli takibi. İki parça kapalı kaldı: Kuzey'in çizgi izleme kuralı kazandırmadı; "geri mi, dönüş mü" hesabı ise gövdeyi gereksiz yere kaldırıma sarkıttı.

### Son sınavlar (her biri 120 yeni senaryo × 2 konum hatası × 3 beyin, ayrı tohumlarla)

Üç sınav yaptık. İlk ikisinden sonra beyni değiştirdiğimiz için her seferinde yeni tohum kullandık. Üçü de aşağıda.

| Sınav | Sürüm | Teker ≤ 0,30 m | Gövde ≤ 0,50 m | Çarptı | Sonra ne oldu? |
|---|---|---|---|---|---|
| 1 (41000+) | ilk birleşik | 236/240 | 221/240 | 0 | Kalan 4 koşunun 3'ü yeni eklenen manevradandı; düzeltildi |
| 2 (45000+) | düzeltilmiş | 238/240 | 226/240 | 0 | Şart sağlandı, ama gövde kaldırıma gereğinden çok sarkıyordu; C4 kapatıldı |
| **3 (46000+)** | **son sürüm (`SAKIN`)** | **239/240** | **231/240** | 0 | İki ölçüde de iki sistemden iyi: **varsayılan yapıldı** |

**Üçüncü sınavın tam tablosu:**

| Senaryolar | Konum hatası | Beyin | Vardı | Çarptı | Teker >0,30 | Teker >0,50 | Yanlış "kapalı" | **Temiz ≤0,30** | Temiz ≤0,50 | Çeviri yüzünden kalan | Ortak süre (sn) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| bizim üreteç | 0,3 m beyaz | Birleşik (son sürüm) | 60/60 | 0 | 0 | 0 | 0 | **60** | 60 | 0 | 86 |
| bizim üreteç | 0,3 m beyaz | Bizim (eski) | 58/60 | 0 | 0 | 0 | 1 | **58** | 58 | 1 | 84 |
| bizim üreteç | 0,3 m beyaz | Kuzey'in | 58/60 | 0 | 0 | 0 | 0 | **58** | 58 | 0 | 88 |
| bizim üreteç | 0,6 m gezen | Birleşik (son sürüm) | 59/60 | 0 | 0 | 0 | 1 | **59** | 59 | 0 | 87 |
| bizim üreteç | 0,6 m gezen | Bizim (eski) | 59/60 | 0 | 0 | 0 | 1 | **58** | 58 | 1 | 87 |
| bizim üreteç | 0,6 m gezen | Kuzey'in | 56/60 | 0 | 17 | 8 | 1 | **39** | 48 | 0 | 90 |
| Kuzey'in üreteci | 0,3 m beyaz | Birleşik (son sürüm) | 60/60 | 0 | 0 | 0 | 0 | **60** | 60 | 0 | 113 |
| Kuzey'in üreteci | 0,3 m beyaz | Bizim (eski) | 56/60 | 0 | 0 | 0 | 3 | **53** | 53 | 0 | 110 |
| Kuzey'in üreteci | 0,3 m beyaz | Kuzey'in | 60/60 | 0 | 0 | 0 | 0 | **60** | 60 | 0 | 118 |
| Kuzey'in üreteci | 0,6 m gezen | Birleşik (son sürüm) | 60/60 | 0 | 0 | 0 | 0 | **60** | 60 | 0 | 113 |
| Kuzey'in üreteci | 0,6 m gezen | Bizim (eski) | 56/60 | 0 | 0 | 0 | 3 | **53** | 53 | 0 | 110 |
| Kuzey'in üreteci | 0,6 m gezen | Kuzey'in | 58/60 | 0 | 14 | 6 | 2 | **44** | 51 | 0 | 138 |

| Beyin | Temiz ≤0,30 (%95 aralık) | Temiz ≤0,50 | Çarptı | Çeviri çıkarılınca temiz ≤0,30 |
|---|---|---|---|---|
| Birleşik (son sürüm) | 239/240 = %99.6 (%97.7–99.9) | 239/240 | 0 | 239/240 = %99.6 (%97.7–99.9) |
| Bizim (eski) | 222/240 = %92.5 (%88.5–95.2) | 222/240 | 0 | 222/238 = %93.3 (%89.4–95.8) |
| Kuzey'in | 201/240 = %83.8 (%78.6–87.9) | 217/240 | 0 | 201/240 = %83.8 (%78.6–87.9) |

Hepsinin vardığı yolculuklarda süre farkı (sn, %95 aralık):
- Bizim (eski) − Birleşik (son sürüm): -2 (-4 … +0), n=221
- Kuzey'in − Birleşik (son sürüm): +8 (+3 … +14), n=221

(Birinci ve ikinci sınavın bütün koşuları: `sonuclar/birlesik_son_sinav_1.csv`, `_2.csv`; üçüncü: `_3.csv`.)

Tek kalan koşu: S2_46017 (gezen hata). Kamyon boşluğun dibinde takıldı, geri çekilemedi ve geçilebilir yola "kapalı" dedi; çarpmadan durdu.

**İki yol dışı ölçüsü neden ayrı?** Kuzey tekerin, biz gövdenin yol dışına çıkışını ölçüyorduk. Kuzey'in sürücüsü gövdenin kaldırımın üstünden geçmesine izin veriyor, bu yüzden gövde ölçüsünde çok düşük görünüyor; bu onun için bir hata değil, tasarım tercihi. İki ölçü birlikte:

| Sınav | Beyin | Teker ≤ 0,30 m (Kuzey'in ölçüsü) | Gövde ≤ 0,30 m | Gövde ≤ 0,50 m (bizim eski ölçü) | Çarptı |
|---|---|---|---|---|---|
| ortak sınav (B4) | Bizim (eski) | 224/240 | 214 | 222 | 0 |
| ortak sınav (B4) | Kuzey'in | 201/240 | 63 | 100 | 0 |
| son sınav 1 | Birleşik | 236/240 | 209 | 221 | 0 |
| son sınav 1 | Bizim (eski) | 223/240 | 215 | 222 | 0 |
| son sınav 1 | Kuzey'in | 192/240 | 50 | 88 | 0 |
| son sınav 2 | Birleşik | 238/240 | 210 | 226 | 0 |
| son sınav 2 | Bizim (eski) | 218/240 | 208 | 216 | 0 |
| son sınav 2 | Kuzey'in | 194/240 | 57 | 87 | 0 |
| son sınav 2 | Birleşik (son sürüm) | 237/240 | 219 | 232 | 0 |
| **son sınav 3** | Birleşik (son sürüm) | 239/240 | 222 | 231 | 0 |
| **son sınav 3** | Bizim (eski) | 222/240 | 209 | 221 | 0 |
| **son sınav 3** | Kuzey'in | 201/240 | 57 | 91 | 0 |

**Karar:** Son sürüm iki ölçüde de iki sistemin altında değil ve çarpması yok. Önceden yazılan kural gereği varsayılan yapıldı (`beyin/ayar.py`, `VARSAYILAN = SAKIN`). C4'ü kapatma kararını ikinci sınavı gördükten sonra verdik; üçüncü sınav bu yüzden yapıldı.

### Yokuş

| En çok yokuş | Sabit 0,3 m eşiği: zemini engel sanma | Işınsal yürüyüş |
|---|---|---|
| %0 | %0.0 | %0.0 |
| %3 | %0.74 | %0.0 |
| %6 | %1.79 | %0.0 |

Sınav (20 yeni yolculuk, dalgalı arazi, gezen hata):

| Senaryolar | Konum hatası | Beyin | Vardı | Çarptı | Teker >0,30 | Teker >0,50 | Yanlış "kapalı" | **Temiz ≤0,30** | Temiz ≤0,50 | Çeviri yüzünden kalan | Ortak süre (sn) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Kuzey'in üreteci | 0,6 m gezen | Birleşik (son sürüm de aynı: 20/20) | 20/20 | 0 | 0 | 0 | 0 | **20** | 20 | 0 | – |
| Kuzey'in üreteci | 0,6 m gezen | Bizim (eski) | 0/20 | 0 | 0 | 0 | 20 | **0** | 0 | 0 | – |
| Kuzey'in üreteci | 0,6 m gezen | Kuzey'in | 20/20 | 0 | 5 | 2 | 1 | **15** | 18 | 0 | – |

### CARLA doğrulaması

Büyük kamyon (7,9 × 2,9 m), 0,6 m sabit konum hatası, Town01 ve Town02. S1 engelsiz, S2 yandan geçilir engel, S3 kapalı yol.

| Sürüm | Tohum | S1 | S2 | S3 | Çarptı | Gövde taşması en çok |
|---|---|---|---|---|---|---|
| C4 açık | 42000–42004 | 5/5 | 5/5 | **3/5 (kaldı)** | 0 | 0,52 m |
| **Son sürüm (C4 kapalı)** | 42100–42104 | 5/5 | 5/5 | **5/5** | 0 | 0,34 m |

Şart her birinde en az 4/5 ve çarpma 0'dı. C4 açık sürüm S3'te kaldı: iki yolculuk, manevrada gövde 0,50 m sınırını aştığı için durduruldu. Son sürüm şartı sağladı (`sonuclar/birlesik_carla.csv`).

### Büyük kamyon Kahramanmaraş'a girebiliyor mu?
7,9 m'lik kamyonun girip çıkabildiği yol oranı manevrayla **%5,8'den %31,7'ye** çıktı (üst sınır %80,4). 5,2 m'lik kamyonda %53'ten %77,6'ya. Bu yalnız geometridir; park etmiş araç ve enkaz yok.
Sürerek de denendi: tek hamleyle hiç ulaşılamayan 20 hedefin 13'üne vardı, eski beyin hiçbirine (`sonuclar/dar_yolculuk_sakin.csv`). Önceki sürümle başka 20 hedefte 9'du. Varanlarda teker yol dışına en çok 0,17 m çıktı; gövde 0,7 m'ye kadar sarktı.

## 5. Sınırlar
1. Yolun kapanma oranı hâlâ bilinmiyor (%31–%69) ve tek ilçeden geliyor. Gerçek yıkık binalarla sınama tek şehir ve tek depremdir.
2. İki sistemin ortak hakemi de bir benzetim. Lidar benzetimi Kuzey'in kodundan, kaldırım benzetimi bizim koddan alındı.
3. Sonuçlar yalnız bu iki senaryo üreteci için geçerlidir. Birleşik beyinle Kuzey'in sistemi arasındaki farkın neredeyse tamamı 0,6 m konum hatasından geliyor; 0,3 m hatada 120/120 ve 118/120.
4. Manevra araması bazen uzun sürüyor (tek arama 20 saniyeye, bir yolculukta toplam 1 dakikaya kadar). Benzetim saati bunu saymıyor; iki sistemde de böyle.
5. Yokuş, düz dünyadaki lidar noktalarını yükseltip alçaltarak benzetildi. Kamyonun yokuşta yavaşlaması ve kayması yok.
6. Konum düzeltme ender olarak yanılıyor: birinci son sınavda bir koşuda bir an 2 m kaydı ve teker yoldan 0,88 m çıktı.
7. Kuzey'in sistemine konum düzeltme eklenmedi. Eklenirse farkın büyük kısmı kapanabilir.

## 6. Sıradaki tek adım
Yapıldı: gerçek yıkık binalarla yarış dördüncü turda koşuldu (Bölüm 2). Güncel durum: [RAPOR4.md](RAPOR4.md).

---
Komutlar: [CALISTIR.md](CALISTIR.md). Zor sorular: [JURI_SORULARI.md](JURI_SORULARI.md). Önceki turlar: [RAPOR2.md](RAPOR2.md), [RAPOR.md](RAPOR.md).
