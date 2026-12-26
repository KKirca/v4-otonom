# Üçüncü turun ölçütleri

26 Aralık 2026, 14:55. **Ölçümlerden önce yazıldı ve commit edildi; sonuca göre değişmez.** Geliştirme tohumları 0–99, sınav tohumları 40000 ve üstü (B'de kullanıcının verdiği kümeler: bizim 60 senaryo ve Kuzey'in 5000+ tohumları). Her sınav bir kez koşulur. Kod düzeltilip yeniden koşulursa yeni tohum kullanılır, iki sonuç da yazılır.

## A. Kapatma oranı

**Kaynak sayım** (`yol_taze_kuzey.json` + `yol_etiket/`; kendim saydım): S7'nin kapattığı 81 yol parçasında 18 kapalı, 23 kısmen, 18 açık, 22 kararsız.
18/36 = %50 (eski sayı: kısmen ve kararsız sayılmadı). Kısmen geçilir sayılırsa 18/59 = %31, geçilmez sayılırsa 41/59 = %69. S7'nin "belirsiz" dediği 28 parçada 2 kapalı, 6 kısmen, 20 açık, 11 kararsız: 2/22 = %9.

**Yeni hasar modeli (yol başına):** yol = iki kavşak arası, en çok 100 m'lik parça (etiketlerle aynı ölçü). Yolun "kapat" sınıfında en az bir yıkık binası varsa yol **bir kez** çekilen zarla, `pi` olasılıkla kapanır; yeri o binalardan rastgele birinin önüdür. Yalnız "belirsiz" sınıfında yıkığı varsa olasılık %9'dur (bu sayı taramada sabit). Kamyonun inancı da aynı modeli kullanır.

**A3 yarışı:** `pi` = 0,30 0,40 0,50 0,60 0,70; Maraş ve İslahiye işaret oranları; tohum 40000–40199 (200 yolculuk). Yöntemler: uydusuz (a), yedekli S7 (b2), yeni yöntem (c1, katsayı 0,7; yeniden ayarlanmaz), gerçeği bilen (d). c1, beş oranın her birini "biliyor sanarak" da koşar (5 × 5).
- Kazanç = a − c1 ortalama süresi. **Kesin** = eşleştirilmiş önyüklemenin %95 aralığı bütünüyle sıfırın bir yanında.
- "Kazanç şu orandan sonra kesinleşiyor": o oranda ve taramadaki daha büyük bütün oranlarda, oranı doğru bilen c1'in kazancının kesin olduğu en küçük oran. Yoksa "taranan aralıkta kesinleşmiyor" yazılır.
- Geçme şartı yok; sonuç ne çıkarsa rapordaki "34 sn" cümlelerinin yerine o yazılır.

**A4:** `maras_gercek_yikik.geojson` varsa yarış aynı ayarlarla o binalarla koşulur, ayar değişmez. Dosya yoksa ATLANDI.

## B. Ortak sınav

**Hakem** ikisinden de bağımsız yazılır (`ortak/`), iki beyni de aynı biçimde çalıştırır:
- Kamyon 8,0 × 2,5 m, dingil 4,5 m, arka dingilden arka tampona 2,1 m, en çok 40° direksiyon.
- Hareket modeli iki projenin kendi modellerinin tam ortası: direksiyonda 0,1 sn ölü süre + 0,125 sn birinci derece gecikme, 35°/sn; ivmede 0,175 sn gecikme; en çok 1,35 m/s² gaz, 5 m/s² fren; dönüşte hafif açılma (0,0075).
- Algılayıcılar ikisine de aynı tohumla aynı verilir: 48 halkalı lidar (Kuzey'in benzetimi), hız (%1), dönme hızı, yön (0,5°), konum, kaldırım noktaları. Her beyin tasarımında olanı kullanır.
- Konum hatası: (1) 0,3 m beyaz gürültü, (2) 0,6 m gezen hata (30 sn hafızalı). Hakem gerçek konumu kullanır.

**Ölçüler, koşu başına:** vardı (B'ye 6 m içinde durdu; "çıkmaz" senaryosunda: açık yol olmadığını söyleyip çarpmadan durdu), çarptı, tekerin ve gövdenin yol dışına en çok çıkışı, süre, yanlış "kapalı" (bildirilen yer, gerçekten kapatan bir engele 15 m'den uzak).
**Temiz varış** = vardı + çarpma yok + teker yol dışı ≤ sınır + yanlış "kapalı" yok; sınır 0,30 m ve 0,50 m için ayrı yazılır. Yol dışına çıkış koşuyu durdurmaz. Süre sınırı 900 sn.
- Kuzey'in senaryolarında B, hedef kavşağın 5 m gerisidir (gelinen koldan): onun sürücüsü orada durur.

**Çeviri hatası** beyin hatasından şöyle ayrılır: aynı senaryonun **engelsiz ve konum hatasız** denetim koşusu da kalıyorsa ya da beyin daha yola çıkmadan "rota yok" diyorsa (kendi biçiminde rota varken) koşu "çeviri" sayılır, ayrı sütunda yazılır.
Hakemin kendisi de sınanır: her beyin kendi senaryolarında, kendi eski benzetiminde aldığı sonuca yakın sonuç almalı (geliştirme tohumları).

Geçme şartı yok; tablo 2 beyin × 2 senaryo takımı × 2 konum hatası.

## C. Birleştirme

**Tek parça kabulü (geliştirme tohumları, ortak hakem, bizim beyin):** parça açıkken temiz varış (0,30 m) sayısı artıyorsa ve çarpma artmıyorsa AÇIK. Sayı eşitse yalnız ortalama süre en az %5 kısalıyorsa ve çarpma artmıyorsa AÇIK. Yoksa KAPALI kalır.
**Yokuşta zemin ayırma** düz dünyada fark edemez: yokuşlu sahnede yanlış engel noktası oranı ve yolculuk sonucuyla ölçülür.
**Manevra ve dar sokak:** 7,9 m'lik kamyonun Kahramanmaraş'ta girip çıkabildiği yol oranı, ileri-geri manevra açıkken yeniden ölçülür (yalnız geometri; geçme şartı yok).

**Son sınav (yeni tohumlar):** bizim üreteç 41000–41019 (S1, S2, S3), Kuzey'in üreteci 41000–41019 (sürüş, enkaz, kapalı): 120 senaryo × 2 konum hatası × 3 beyin (bizim eski, Kuzey'in, birleşik).
**Birleşik varsayılan olur, ancak ve ancak:** toplam temiz varışı (0,30 m) ikisinin de altında değilse VE çarpması ikisinden de çok değilse. Değilse varsayılan yapılmaz.
**CARLA doğrulaması:** birleşik beyinle S1, S2, S3'ten 5'er (tohum 42000+): her birinde en az 4/5 varış ve toplam çarpma 0.

## Ek (26 Aralık 2026, 16:00; aşağıdaki sınavlardan önce yazıldı)
Dört parçaya iki küçük parça eklendi; kabul kuralı aynıdır:
- **C5 bekleme:** "yol kapalı" demeden önce en az 14 sn beklemek (Kuzey'in sürücüsündeki kural).
- **C6 dar kavşak:** başka yol kalmadıysa, tek hamlede dönülemeyen kavşaktan ileri-geri manevrayla dönmek. Ortak senaryolarda sıkça gerekmez; ölçümü ayrıdır: `araclar.dar_yolculuk 43000 20`: 7,9 m'lik kamyon, Kahramanmaraş merkezi, tek hamlelik rotası OLMAYAN 20 yolculuk. Eşik yok, yalnız rapor. Kabul: en az 5/20 varır, varanlarda teker yol dışı ≤ 0,30 m, çarpma yok; ortak geliştirme setinde sonuç kötüleşmez.
- **C3 yokuş sınavı:** Kuzey'in üretecinden sürüş 44000–44009 ve enkaz 44000–44009, dalgalı arazi (en çok %6 yokuş), gezen hata; üç beyin.

## İkinci son sınav (26 Aralık 2026, 16:45; koşulmadan önce yazıldı)
İlk son sınavda birleşik beyin S2_41001'de kaldı (iki konum hatasında da): engelin yanından yapılan manevra, kamyonu devam edemeyeceği bir poza bıraktı. Kod düzeltildi: manevra yalnız son çare, bitiş pozundan yol kurulabildiği baştan denetleniyor. Aynı sınavda K41011 (gezen) da kaldı; yalnız ileri giden manevrada geliş izi artık korunuyor. Sınırda ölçülen boşluğa (3,0–3,3 m) "kapalı" demeden önce geriden bir daha bakılıyor. K41016'daki 0,88 m teker taşması konum düzeltmenin bir anlık 2 m yanılmasından; ona dokunulmadı. Yeni sürüm **yeni tohumlarla** (iki üreteçte de 45000–45019) aynı ölçüt ve aynı kabul kuralıyla koşulur. Varsayılan kararı bu ikinci sınava göre verilir; ilk sınavın sonucu da aynen yazılır. Bu sınavdan sonra beyin değişmez.

## Üçüncü ve son sınav (26 Aralık 2026, 18:00; koşulmadan önce yazıldı)
İkinci sınavda birleşik beyin şartı sağladı (238/240). Ama o sınav yalnız **tekerin** yol dışına çıkışına bakıyordu. Bizim eski ölçümüz **gövdenin** 0,50 m'den çok sarkmamasıydı; ona göre birleşik beyin kendi 60 senaryomuzda 60/60'tan 56/60'a düştü. Neden: C4, geri geri çıkabilecekken de manevrayı seçiyor. C4 kapatılınca (ayar adı `SAKIN`) aynı 60 senaryoda 60/60, ikinci sınavın tohumlarında teker ölçüsüyle 237/240, gövde ölçüsüyle 232/240 (C4 açıkken 226).
Bu değişiklik sonuç görüldükten sonra yapıldı, bu yüzden yeni tohumlarla sınanır: iki üreteçte de **46000–46019**, iki konum hatası, üç beyin (eski, Kuzey'in, SAKIN).
**Kabul:** temiz varış **iki ölçüde de** (teker ≤ 0,30 m; gövde ≤ 0,50 m) iki sistemin de altında olmayacak ve çarpma ikisinden de çok olmayacak. Tutmazsa varsayılan yapılmaz. Bundan sonra başka sürüm denenmez.
CARLA doğrulaması da bu sürümle yapılır: S1, S2, S3'ten 5'er, tohum 42100+.
