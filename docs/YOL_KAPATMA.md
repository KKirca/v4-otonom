# Yol kapatma kuralı: neden, seçenekler, öneri

**Bölüm 0–3 ölçümden ÖNCE yazıldı ve gönderildi. Sonuçlar Bölüm 4'ten başlar.** Bölüm 0–10 yazılırken varsayılan kural 25 m idi (K-18); K-19 ile S7 oldu (Bölüm 12).

## 0. Soru

K-18 ile Kahramanmaraş'ta rastgele çiftlerin %68,9'unda açık rota kalmadı. Kural kaba mı, yoksa sonuç gerçek mi? "Açık rota kalsın" diye bir hedef **yoktur**. Açık rota oranı yalnız raporlanır, seçimde kullanılmaz.

## 1. Etiketler (kurallara bakılmadan önce verildi)

- **Bu etiketleri bir yapay zekâ (Claude) verdi. Kuzey 23'ünü ayrıca kontrol etti** (2026-12-24, sonuç Bölüm 7). Öbür 37 etiket yalnız yapay zekânındır. Öneri, K-19 onaylanana kadar geçicidir.
- İslahiye'de, BRIGHT'a göre yıkık binaya 30 m'den yakın 241 yol parçasından 60'ı seçildi (tohum 0; 30 ana cadde, 30 ara sokak). 100 m'den uzun yolun, yıkık binaya en yakın 100 m'si alındı.
- Kesitte yalnız numara ve yol çizgisi vardı. Tanımlar: **açık** = yolda enkaz görünmüyor; **kısmen** = enkaz yola taşmış ama geçiş kalmış; **kapalı** = enkaz yolu boydan boya kesiyor; **kararsız** = gölge, bulanıklık ya da görüntü boşluğu yüzünden görünmüyor.
- İkinci bakışta sıra karışıktı, resimler döndürülmüş ve numarasızdı. Etiketler `67c4d59` ile gönderildi.

| Etiket | Ana cadde | Ara sokak | Toplam |
|---|---|---|---|
| Açık | 23 | 17 | 40 |
| Kısmen | 2 | 2 | 4 |
| Kapalı | 1 | 2 | 3 |
| Kararsız | 4 | 9 | 13 |

- İki bakışın uyumu %100 (60 / 60). **Bu sayı iyimserdir:** iki bakışı aynı yapay zekâ aynı oturumda yaptı, bazı kesitler tanınabiliyordu. Bağımsız uyum ölçüsü değildir.
- **En büyük sınır: yalnız 3 kapalı ve 4 kısmen örnek var.** "Kapalıyı yakalama" oranı çok belirsizdir.
- Görüntüler 7 Şubat (iki sahne) ve 13 Şubat 2023 (bir sahne) tarihli. Kesitlerde iş makineleri var; bazı yollar çekimden önce temizlenmiş olabilir. Etiket "deprem anını" değil "çekim anını" gösterir.

## 2. Yayınlardan alınan değerler

| Değer | Sayı | Kaynak |
|---|---|---|
| Enkazın ön cepheden taşması, 3 / 4 / 5 / 6 kat | 7,81 / 8,71 / 10,55 / 11,30 m (22 / 86 / 48 / 20 bina) | Korkmazyürek, Kahraman, Polat 2025, *Sustainability* 17(3):1254, Tablo 4. 6 Şubat 2023, Elbistan, uydu ölçümü |
| Aynı yayında 1–2 katlı ayrık evler | Yolu kesecek enkaz görülmediği için çalışmaya alınmamış | Aynı yayın, Yöntem |
| Aynı yayında bina yüksekliğini aşan enkaz | Ön cephede binaların %40'ından çoğu | Aynı yayın, Bölüm 4 |
| Ahşap binada taşma | 0,31 × yükseklik + 1,10 m; standart sapma 1,11 m | Moya ve ark. 2020, *Earthquake Spectra* 36(1):209–231, denklem 2–3 (Kumamoto, LiDAR) |
| Enkaz genişliği, genel | Bina yüksekliğinin 1/2'si ile 2/3'ü | Zhang ve ark. 2024, *Int. J. Disaster Risk Science*, Bölüm 5.1 (derleme) |
| Şerit sayısı ve genişliği | trunk/primary 4 × 3,75; secondary 2 × 3,75; tertiary 2 × 3,5; bağlantı 2 × 3,75 m | Zhang ve ark. 2024, Tablo 7 (OSM sınıflarına göre) |
| Ara sokak (residential, living_street, unclassified) | Yön başına 1 şerit, 3,2 m; toplam 6,4 m | SUMO OSM varsayılanları (`osmNetconvert.typ.xml`, varsayılan şerit 3,2 m). Türkiye için ölçülmüş değer **bulunamadı** |
| Araç geçişi | 3,5 m | Görev tanımı. Karşılaştırma: Binaların Yangından Korunması Hk. Yönetmelik m. 22, iç ulaşım yolu en az 4 m |

- Bina yükseklikleri elimizde yok. **Enkaz taşması D = 9,4 m**: Elbistan'daki 176 binanın ön cephe değerlerinin bina sayısıyla ağırlıklı ortalaması. Duyarlılık: 7,8 ve 11,3 m.
- İslahiye'nin 2023-02-05 haritasında `width` ve `lanes` etiketi hiç yok; genişlik yalnız `highway` türünden gelir.

## 3. Yöntem

**Saha.** Asıl saha İslahiye merkezi: BRIGHT'a göre en çok yıkık bina içeren 1 km × 1 km kare (60 yıkık bina), Kahramanmaraş sahasıyla aynı boy. Harita 2023-02-05, 1000 kavşak çifti, tohum 0. Bütün İslahiye karoları (yaklaşık 4,4 × 4,4 km) ikinci saha olarak raporlanır. Yıkık bina kaynağı iki türlüdür: (a) K-18 modelinin "kapat" işaretleri, (b) BRIGHT'ın gerçek yıkık binaları.

**A1, nedenler.** S0 ile açık rotası kalmayan çiftlerde her neden **tek başına** düzeltilir; açılan çiftlerin oranı o nedenin payıdır. Paylar örtüşür, toplamları %100 olmaz.
- Saha sınırı: yol ağı 1 km genişletilir (S6). Dışarıda kapatma yapılmaz, çünkü orası "bilinmiyor".
- Köşe: S4 uygulanır. Arka sıra: S2 uygulanır. Genişlik: S0'ın kapattığı yol, S3'e göre geçiş kalıyorsa açılır. Tek yön: bütün yollar iki yönlü sayılır.
- Uç kavşak: başlangıcın bütün çıkışları ya da varışın bütün girişleri kapalı olan çiftlerin oranı (düzeltme değil, sayım).

**A3, seçenekler.** Bir bina bir yolu, aşağıdaki koşullarla kapatır:
- **S0** bina ile yol çizgisi arası ≤ 25 m (bugünkü). **S1** ≤ 5, 10, 15 m.
- **S2** 25 m içinde, aradaki doğruda başka bina olmayan **en yakın tek** yol.
- **S3** yolun iki yanından gelen enkaz (D = 9,4 m) düşüldükten sonra 3,5 m'den az yer kalıyorsa kapanır; enkaz yola giriyor ama yer kalıyorsa +50 m gecikme.
- **S4** S0, ama binanın en yakın olduğu nokta yolun kavşak ucuysa (≥ 3 kollu kavşak, uca ≤ 1 m) o kol kapanmaz.
- **S5** S0, ama yalnız yakındaki parça kapanır. Kavşaktan kavşağa geçiş yine yoktur.
- **S6** S0 + yol ağı 1 km geniş; dışarısı "bilinmiyor".
- Birleşimler: **B1** = S1(10 m)+S4, **B2** = S2+S4, **B3** = S3+S4, **B4** = S2+S3+S4, **B5** = S2+S3+S4+S5+S6.

**Etiketle karşılaştırma.** Kuralı modelden ayırmak için BRIGHT'ın yıkık binaları kullanılır. Kural, etiketli parçaya değen bir yeri kapatıyorsa "kapalı" demiş sayılır. Ölçüler: kapalıyı yakalama (n / 3), açığı yanlış kapatma (n / 40), "kısmen"i kapatma (n / 4, ayrı). Kararsızlar girmez.

**Seçim kuralı (ölçümden önce sabitlendi).** (1) Kapalıyı yakalama S0'dan az olmayacak. (2) Kalanlardan açığı en az yanlış kapatan seçilir. (3) Eşitlikte enkaz mesafesi yayına dayanan, sonra daha basit olan seçilir. S5 ve S6 geçilebilirlik kararını değiştirmez, ayrıca değerlendirilir. **Açık rota oranı seçimde kullanılmaz.** Öneri "geçici"dir.

**Rota ölçüleri.** Kapanan yol sayısı (çift yönlü yol bir kez), açık rota oranı, ortalama uzama (yalnız S0'da da açık rotası olan çiftlerde, enkazsız en kısa yola göre), adres erişimi (yol üzerinde rastgele 1000 nokta çifti, tohum 0; kapalı parçadaki noktaya ulaşılamaz).

**Kahramanmaraş.** Yalnız S0 ve S0+S6 ölçülür. Öbür seçenekler orada denenmez.

---
# SONUÇLAR (2026-12-24; Bölüm 0–3'ten sonra ölçüldü)

Bütün sayılar `logs/yol_kapatma_islahiye.md` ve `logs/yol_kapatma_maras.md` dosyalarındadır; `python -m scripts.yol_kapatma islahiye` ve `... maras` ile yeniden üretilir. Yöntemden tek sapma: A1'e "yalnız arka sıra" satırı sonradan eklendi, çünkü S2 hem arka sırayı ayıklıyor hem binayı tek yola indiriyor.

## 4. Neden açık rota kalmıyor? (S0, İslahiye merkezi, 1000 çift)

**Gerçek yıkık binalarla da açık rota kalmıyor: BRIGHT ile çiftlerin %92,4'ü, model işaretleriyle %36,3'ü kapalı. Demek ki asıl sorun modelde değil, kuraldadır.**

| Tek başına düzeltilen neden | Model: açılan pay (363 kapalı çift) | BRIGHT: açılan pay (924 kapalı çift) |
|---|---|---|
| Bir bina birçok yolu kapatıyor (S2: bina başına tek yol) | %97,0 | %93,1 |
| Geniş yol dar sokakla aynı sayılıyor, enkaz 25 m'ye taşıyor varsayılıyor (S3) | %46,8 | %60,9 |
| Köşedeki bina kavşağın kollarını kapatıyor (S4) | %39,1 | %13,6 |
| Tek yön kuralı | %38,6 | %1,3 |
| Yol ağı saha sınırında kesiliyor (S6) | %37,5 | %28,9 |
| Yalnız arka sıra binalar | %2,8 | %1,1 |
| Uç kavşağın bütün kolları kapalı (yalnız sayım) | %64,5 | %54,4 |

- Paylar örtüşür, toplanmaz. S3 satırında kazancın çoğu mesafeden gelir: ara sokakta S3 yaklaşık 9,7 m'lik bir mesafe kuralına denktir.
- Arka sıra binalar beklenenin tersine önemsiz çıktı.
- 4,4 × 4,4 km'lik geniş sahada kapalı oran modelle %11,3, BRIGHT ile %26,3. Küçük ve en çok yıkılmış kare, sonucu ağırlaştırıyor.
- **Kahramanmaraş (yalnız S0 ve S0+S6):** açık rota %31,1 → %63,8. Kapalı 689 çiftin yaklaşık %47'si, 1 km'lik karenin dışından dolaşılamadığı için kapalıymış. Açılan rotalar "bilinmiyor" bölgesinden geçer: 638 açık rotanın 339'u saha dışını kullanır, oradaki hasar bilinmez.

## 5. Seçenekler

Etiket sütunları BRIGHT binalarıyla, öbür sütunlar İslahiye merkezinde model işaretleriyle. Açık rota oranı **seçimde kullanılmadı**.

| Seçenek | Kapalıyı yakalama | Kısmeni kapatma | Açığı yanlış kapatma | Kapanan yol (275) | Açık rota | Ort. uzama | Adres erişimi |
|---|---|---|---|---|---|---|---|
| S0 (bugünkü, 25 m) | 3 / 3 | 4 / 4 | 33 / 40 | 54 | %63,7 | 139 m | %52,7 |
| S1, 5 m | 2 / 3 | 2 / 4 | 6 / 40 | 8 | %83,5 | 44 m | %80,7 |
| S1, 10 m | 2 / 3 | 2 / 4 | 9 / 40 | 21 | %80,0 | 76 m | %72,5 |
| **S1, 15 m** | **3 / 3** | 4 / 4 | **23 / 40** | 31 | %77,1 | 96 m | %66,2 |
| S2 cephe | 2 / 3 | 0 / 4 | 9 / 40 | 16 | %98,9 | 40 m | %85,4 |
| S3 genişlik | 2 / 3 | 2 / 4 | 9 / 40 | 20 | %80,7 | 78 m | %73,6 |
| S4 köşe | 2 / 3 | 3 / 4 | 21 / 40 | 33 | %77,9 | 128 m | %61,6 |
| S5 parça | 3 / 3 | 4 / 4 | 33 / 40 | 54 | %63,7 | 139 m | %69,6 |
| S6 geniş ağ | 3 / 3 | 4 / 4 | 33 / 40 | 58 | %77,3 | 137 m | — |
| B1 = 10 m + S4 | 2 / 3 | 1 / 4 | 8 / 40 | 17 | %83,5 | 76 m | %74,3 |
| B2 = S2 + S4 | 2 / 3 | 0 / 4 | 9 / 40 | 16 | %98,9 | 40 m | %85,4 |
| B3 = S3 + S4 | 2 / 3 | 1 / 4 | 8 / 40 | 17 | %83,5 | 77 m | %74,3 |
| B4 = S2 + S3 + S4 | 2 / 3 | 0 / 4 | 6 / 40 | 11 | %100,0 | 24 m | %90,8 |
| B5 = B4 + S5 + S6 | 2 / 3 | 0 / 4 | 6 / 40 | 12 | %100,0 | 22 m | — |

S3'te enkaz mesafesi 7,8 m alınırsa sonuç değişmiyor (2 / 3, 9 / 40); 11,3 m alınırsa 2 / 3, 11 / 40.

## 6. Geçici öneri: S1, 15 m

**Gerekçe.** Ölçümden önce yazılan kurala göre kapalıyı yakalama S0'dan düşük olamaz. Bunu sağlayanlar içinde açık yolu en az yanlış kapatan S1 (15 m): 33 yerine 23. Yayınla da çelişmiyor: 6,4 m'lik sokakta 15 m, yol kenarından 11,8 m eder; Elbistan'da 6 katlı binaların ortalama taşması 11,3 m.

**Zayıf yanları, açıkça:**
- Karar **tek bir yola** dayanıyor (parça 48, ana cadde, yıkık binaya 13,3 m). O etiket yanlışsa sıralama değişir ve 10 m / genişlik kuralları öne geçer.
- 15 m hâlâ açık yolların 23 / 40'ını (%58) yanlış kapatıyor. S3 yayına daha doğrudan dayanıyor ve 9 / 40 veriyor, ama kapalı bir yolu kaçırdı. En güçlü rakip odur.
- Etiketleri yapay zekâ verdi; Kuzey'in kontrolü Bölüm 7'de. Görüntü depremden 1–7 gün sonra çekildi, temizlenmiş yol "açık" görünür.
- S5 ve S6 geçilebilirlik kararını değiştirmiyor. S5 adres erişimini %52,7'den %69,6'ya çıkardı, S6 saha sınırı sorununu gösteriyor. İkisi 15 m ile birlikte ölçülmedi.

**Açık rota yoksa ne gösterilmeli?** Sayfa bugün "en az temizleme gerektiren rota"yı ve kapalı parça sayısını veriyor. Öneri: "Açık rota yok" yazısı kalsın, altına **en az riskli geçiş** çizilsin, her engel haritada 1, 2, 3 diye numaralansın, yanında nedeni (EMSR / fay / model) ve uzunluğu yazsın. İslahiye merkezinde açık rotası olmayan çiftlerde en az riskli geçişte medyan 2 engel var (S0: en çok 6; 15 m: en çok 4). "Geçilebilir" denmemeli. Saha dışından geçen rota ayrı renkte ve "bilinmiyor" diye gösterilmeli.

Karşılaştırma şekli: `outputs/yol_kapatma_karsilastirma.png` (`python -m scripts.yol_sekil`).

## 7. Kuzey'in kontrolü

`outputs/yol_kontrol/yol_kontrol.html`: 23 resim (13 kararsız + emin olunanlardan rastgele 10), karışık sırada. Sayfada hangisinin hangisi olduğu, yapay zekânın kararı ve kuralların dediği yazmaz. İnen CSV ile:

`LC_ALL=C python -m scripts.yol_kontrol cevap ~/İndirilenler/yol_kontrol_cevap.csv`

Betik 10 örnekte uyumu ölçer, kararsızlara verilen cevapları ekler ve aynı seçim kuralını yeniden uygular. Öneri değişiyorsa "DEGISTI" yazar. Kontrol bitince öneri Kahramanmaraş'ta **bir kez** ölçülür.

### Sonuç (2026-12-24, `docs/yol_etiket/kuzey_cevap.csv`)

- **Uyum 7 / 10.** Üç farkın üçünde de Kuzey yolu daha kapalı gördü: parça 23 (kısmen → kapalı), 34 ve 37 (açık → kısmen). Yapay zekânın etiketleri yolları olduğundan açık gösteriyor olabilir; 10 örnek bunu kanıtlamaya yetmez. Kontrol edilmeyen 37 etikette de benzer farklar beklenmeli.
- Yapay zekânın %100 iç uyumu gerçekten iyimsermiş.
- 13 kararsızın 11'i etiket aldı: 6 açık, 4 kısmen, 1 kapalı (parça 14). 2'si yine görünmüyor.
- **Öneri değişmedi: S1, 15 m** (yalnız kararsızlar eklenince de, farklı olanlarda Kuzey'in cevabı alınınca da).

Kuzey'in cevaplarıyla (44 açık, 9 kısmen, 5 kapalı, 2 kararsız):

| Seçenek | Kapalıyı yakalama | Açığı yanlış kapatma |
|---|---|---|
| S0, 25 m | 5 / 5 | 36 / 44 |
| **S1, 15 m** | **5 / 5** | **26 / 44** |
| S4, köşe | 4 / 5 | 23 / 44 |
| S1, 10 m | 3 / 5 | 11 / 44 |
| S3, genişlik | 3 / 5 | 11 / 44 |
| B1, B3 | 3 / 5 | 8 / 44 |

**Kanıt ne kadar güçlendi?** Biraz. 10 m ve S3 artık iki kapalı yolu kaçırıyor (parça 23 ve 48). Ama 15 m'nin birinciliği hâlâ parça 48'e bağlı: o etiket çıkarılınca kural S4'ü seçiyor. Parça 48 Kuzey'in 23 resmi içinde yoktu, yani **kararı belirleyen yolu bir insan henüz kontrol etmedi.** 15 m açık yolların 26 / 44'ünü (%59) yanlış kapatmaya devam ediyor.

---

# 8. TAZE SINAMA (yöntem, 2026-12-24; etiketlerden ve karşılaştırmadan ÖNCE yazıldı)

## 8.1 Ayar: uyuşmadığımız üç yolda yapay zekâ neyi kaçırdı?

| Parça | Yapay zekâ | Kuzey | Kaçan şey |
|---|---|---|---|
| 23 | kısmen | kapalı | Çizginin güney ucu molozun **içinde** bitiyor. Yapay zekâ yandaki öbür şeritte insan ve araç görüp "geçiş var" dedi. Oysa soru çizginin üstündeki yoldu. |
| 34 | açık | kısmen | Kuzeydeki büyük yığının eteği yol yüzeyine taşıyor ve yolu daraltıyor. Yapay zekâ "yığın yol kenarında bitiyor" dedi. |
| 37 | açık | kısmen | Beyaz çatılı binanın dibindeki küçük döküntü yolun üstünde. Yapay zekâ gördü ama önemsemedi. |

Ortak hata: yolun **ortasına** ve genel haline bakıldı, **en kötü noktasına** bakılmadı. İlk 60'ın etiketleri değiştirilmedi.

**Netleşen tanım.** Çizgi baştan sona, iki ucu dahil izlenir. Etiketi **en kötü nokta** belirler.
- **Açık:** yol yüzeyinin hiçbir yerinde, kenarı dahil, moloz ya da döküntü yok.
- **Kısmen:** yol yüzeyinde az da olsa moloz ya da döküntü var, ama yanından bir araç geçecek kadar (yaklaşık 3,5 m; bir arabanın boyundan biraz az) temiz yer kalmış.
- **Kapalı:** en az bir noktada moloz yolu kesiyor ya da araç geçecek yer bırakmıyor. Çizgi molozun içinden geçiyorsa ya da içinde bitiyorsa da kapalıdır. Bölünmüş yolun öbür şeridi, kaldırım ve boş arsa "geçiş" sayılmaz.
- **Kararsız:** yolun, sonucu değiştirebilecek bir bölümü gölge, ağaç, bulanıklık ya da görüntü boşluğu yüzünden görünmüyor. Görünen bölümde yolun kapalı olduğu belliyse etiket yine kapalıdır.

## 8.2 Yeni seçenek S7

**Bu fikir ilk 60 parçanın sonucu görüldükten SONRA çıktı.** Bu yüzden ilk 60 parçayla sınanması kanıt sayılmaz; yalnız aşağıdaki 181 taze parçada sınanır.

- S3'e göre enkazdan sonra 3,5 m'den az yer kalıyorsa yol **kapanır** (D = 9,4 m).
- Kapanmıyor ama yıkık bina yol çizgisine 15 m ya da daha yakınsa yol **belirsiz** olur, +50 m gecikme alır.
- S3'ün kendi gecikmesi (enkaz yola giriyor ama yer kalıyor) S7'de ayrıca eklenmez; yalnız 15 m koşulu geçerlidir.
- 3,5 m, 9,4 m, 15 m ve 50 m sonuca göre değiştirilmeyecek.

## 8.3 Örnek ve etiketleme

- İlk 60 dışındaki **181 parçanın hepsi** (45 ana cadde, 136 ara sokak; `docs/yol_etiket/taze_secim.csv`, numaralar 101–281).
- Etiketleri yapay zekâ (Claude) verir, yalnız fotoğrafa bakarak. İkinci bakışta sıra başka, resimler döndürülmüş, numaralar gizlidir. İki bakış farklıysa etiket "kararsız" olur.
- Yıkık bina, kural ve model işareti resimlerde yoktur.

## 8.4 Seçim kuralı (Kuzey belirledi, karşılaştırmadan önce sabitlendi)

- **Uyarısız kapalı** = etiketi kapalı, ama kuralın ne kapattığı ne belirsiz dediği yol.
- S7, S1'den (15 m) fazla uyarısız kapalı vermezse **ve** açık yolları daha az yanlış kapatırsa **S7** seçilir. Yoksa **S1 (15 m)**.
- Son karar Kuzey'in ikinci kontrolünden sonra verilir; Kuzey'in etiketi yapay zekânınkinin yerine geçer.

**Ölçmeden önce görülen sınır: bu kural S7'yi neredeyse tanımı gereği seçer.** S7, 15 m içindeki her yolu ya kapatır ya belirsiz yapar; bu yüzden uyarısız kapalısı S1'den (15 m) fazla olamaz. S7'nin kapattığı yollar da neredeyse her zaman S1'in kapattıklarının içindedir. Yani kural ancak eşitlikte S1 der. S7'nin bedeli başka yerde ortaya çıkar: **kapalı bir yolu kapatmayıp yalnız "belirsiz" demesi**, araç oradan geçirilebilir demektir. Seçim kuralı değiştirilmedi, ama her seçenek için şu ikisi de raporlanır: kapalı olup yalnız belirsiz denen yol sayısı ve açık olup belirsiz denen yol sayısı.

---

# 9. TAZE SINAMA: GEÇİCİ SONUÇ (2026-12-24; Bölüm 8 ve etiketlerden sonra ölçüldü; son karar Bölüm 10'da)

**Etiketler yalnız yapay zekânındır. Son karar Kuzey'in ikinci kontrolünden sonra verilir.** Yöntem `d4c0ae0`, etiketler `fb9b627` ile ölçümden önce gönderildi.

- 181 parça: 79 açık, 36 kısmen, 19 kapalı, 47 kararsız. İki bakış 176 / 181 aynı. İki bakışı yine aynı yapay zekâ aynı oturumda yaptı; bu bağımsız bir uyum ölçüsü değildir (ilk 60'ta %100'dü, Kuzey'le uyum 7 / 10 çıktı).

| Seçenek | Kapalıyı kapattı | Kapalıya yalnız belirsiz dedi | Uyarısız kapalı | Açığı yanlış kapattı | Açığa belirsiz dedi |
|---|---|---|---|---|---|
| S0, 25 m | 19 / 19 | 0 | 0 | 61 / 79 | 0 |
| S1, 10 m | 17 / 19 | 0 | 2 | 15 / 79 | 0 |
| S1, 15 m | 19 / 19 | 0 | 0 | 34 / 79 | 0 |
| S3, genişlik | 17 / 19 | 0 | 2 | 15 / 79 | 0 |
| **S7** | 17 / 19 | 2 | 0 | **15 / 79** | 19 |

S3'ün +50 m gecikmesi uyarı sayılmadı, çünkü rota programı onu "belirsiz" diye göstermez.

**Kuralın geçici seçimi: S7.** Uyarısız kapalı S1 (15 m) ile eşit (0), açığı yanlış kapatma 34 yerine 15.

| Bina kaynağı | Seçenek | Kapanan / belirsiz yol (275) | Açık rota | Belirsiz yoldan geçen açık rota | Ort. uzama | Adres erişimi |
|---|---|---|---|---|---|---|
| Model | S0 | 54 / 0 | %63,7 | 0 | 139 m | %52,7 |
| Model | S1, 15 m | 31 / 0 | %77,1 | 0 | 96 m | %66,2 |
| Model | S7 | 20 / 11 | %80,7 | 142 / 807 | 77 m | %73,6 |
| BRIGHT | S0 | 129 / 0 | %7,6 | 0 | 39 m | %4,1 |
| BRIGHT | S1, 15 m | 110 / 0 | %15,6 | 0 | 39 m | %9,1 |
| BRIGHT | S7 | 70 / 40 | %63,9 | 520 / 639 | 28 m | %41,3 |

Rota sayıları yalnız rapordur, seçimde kullanılmadı. Şekil: `outputs/yol_kapatma_karsilastirma_2.png`. Tam çıktı: `logs/yol_taze.md`.

**Zayıf yanları:**
- Kural S7'yi neredeyse tanımı gereği seçiyor (Bölüm 8.4). Asıl soru, S7'nin kapatmayıp yalnız "belirsiz" dediği kapalı yolların kabul edilip edilmeyeceğidir: 2 / 19 (parça 190 ana cadde, 256 ara sokak). Araç bu yollara yönlendirilebilir.
- Gerçek yıkık binalarla S7'nin açık rotalarının 520 / 639'u en az bir belirsiz yoldan geçiyor. "Açık rota arttı" diye okunmamalı.
- 19 kapalı parça birbirinden bağımsız değil: bir kısmı aynı yıkıntının çevresinde. Bazılarında (159, 187, 280) harita çizgisi yolun biraz yanında, yıkılan binanın üstünde duruyor; tanım gereği kapalı sayıldılar.
- Etiketin "bir araç geçecek yer" ölçütü ile S7'nin 3,5 m'si aynı düşünceye dayanıyor. Bu, S3 ve S7'nin işine yarayabilir.
- 181 parça yeni ama aynı ilçeden. Başka ilçede sınanmadı; Kahramanmaraş'ta ölçülmedi.

## 9.1 İkinci kontrol

`outputs/yol_kontrol/yol_kontrol_2.html`: 40 resim = kapalıların hepsi (19) + rastgele 12 açık + rastgele 4 kısmen + rastgele 4 kararsız + ilk 60'tan parça 48. Kapalıların hepsi girsin diye kısmen ve kararsız toplamı 12 yerine 8 oldu. Hangi resmin hangisi olduğu sayfada yazmaz. CSV gelince tek komut:

`LC_ALL=C python -m scripts.yol_taze cevap <csv>`

Uyumu ölçer, Kuzey'in etiketini yapay zekânınkinin yerine koyar, parça 48'i yalnız ilk 60'a işler, bütün tabloları ve şekli yeniden üretir, seçim kuralını uygular (`logs/yol_taze_kuzey.md`).

## 9.2 Seçim kuralına ek şart (2026-12-24, Kuzey'in ikinci kontrolünden ÖNCE eklendi)

Önceki seçim kuralı (Bölüm 8.4) S7'yi yapısı gereği kayırıyordu. Kuzey şu ek şartı koydu:

- Kuzey'in etiketleri işlendikten sonra S7, taze sınamadaki kapalı yolların **en az %80'ini gerçekten KAPATMALI**. "Belirsiz" demek kapatmak sayılmaz.
- Tutmazsa **S1 (15 m)** seçilir. Bölüm 8.4'teki şartlar da geçerlidir.

Bu şart, yapay zekânın etiketleriyle çıkan geçici sonuç (S7: 17 / 19) görüldükten sonra, Kuzey'in ikinci CSV'si işlenmeden önce yazıldı.

---

# 10. SON KARAR (2026-12-24, Kuzey'in ikinci kontrolü işlendi)

**Seçilen kural: S7.** Ek şartın kodu CSV açılmadan önce gönderildi (`4f0484f`). Cevaplar: `docs/yol_etiket/kuzey_cevap_2.csv`. Tam çıktı: `logs/yol_taze_kuzey.md`.

**Uyum (39 taze parça):**

| Yapay zekânın etiketi | Kuzey aynı dedi | Farklı dedikleri |
|---|---|---|
| Kapalı | 18 / 19 | 1 açık |
| Kısmen | **0 / 4** | 2 açık, 2 kapalı |
| Açık | 10 / 12 | 2 kısmen |
| Toplam | 28 / 35 | |
| Kararsız (uyuma girmez) | – | 4 parçanın 4'ü açık |

"Kısmen" etiketi güvenilir değil. Kısmenler seçim kuralına girmiyor, ama yanlarında kaçmış kapalı yollar olabilir.

**Taze sınama, Kuzey'in etiketleri yapay zekânınkinin yerine geçtikten sonra** (84 açık, 34 kısmen, 20 kapalı, 43 kararsız):

| Seçenek | Kapalıyı kapattı | Kapalıya yalnız belirsiz dedi | Uyarısız kapalı | Açığı yanlış kapattı | Açığa belirsiz dedi |
|---|---|---|---|---|---|
| S0, 25 m | 20 / 20 | 0 | 0 | 65 / 84 | 0 |
| S1, 10 m | 18 / 20 | 0 | 2 | 19 / 84 | 0 |
| S1, 15 m | 20 / 20 | 0 | 0 | 38 / 84 | 0 |
| S3, genişlik | 18 / 20 | 0 | 2 | 18 / 84 | 0 |
| **S7** | **18 / 20** | 2 | 0 | **18 / 84** | 20 |

- Uyarısız kapalı: S7 0, S1 (15 m) 0. Şart tuttu.
- Açığı yanlış kapatma: S7 18, S1 (15 m) 38. Şart tuttu.
- Ek şart: S7 kapalıların 18 / 20'sini (%90) kapattı, en az %80 gerekiyordu. **Tuttu.**
- S7'nin kapatmayıp "belirsiz" dediği iki yolu (190 ve 256) Kuzey de kapalı gördü. Bu gerçek bir eksiktir.

**Parça 48 ilk 60'ı değiştirdi.** Yapay zekâ "kapalı", Kuzey "kısmen" dedi. O etiketle ilk 60'ın kuralı artık S1 (15 m) değil **S4** (köşe düzeltmesi) diyor: ikisi de 4 / 4 yakalıyor, yanlış kapatma 23 / 44'e karşı 26 / 44. Yani eski 15 m önerisi tek bir yanlış etikete dayanıyormuş. S4 taze sınamada ölçülmedi; son kararı Bölüm 8.4 ve 9.2'deki kural verir, o da yalnız S7 ile S1 (15 m) arasındadır.

## 10.1 Kontrol edilmeyen etiketlerin belirsizliği

- 181 parçanın **142'sinde etiket yalnız yapay zekânın**: 67 açık, 32 kısmen, 43 kararsız. Kapalı denenlerin hepsi kontrol edildi.
- Kontrol sonuçları kendi sınıflarına yayılınca S7 kapalıların %94'ünü (%95 aralık %89 – %96) kapatıyor, açıkların %36'sını (%14 – %61) yanlış kapatıyor. S1 (15 m) için yanlış kapatma %57 (%32 – %80). Yeniden örneklemelerin %97'sinde kural S7 diyor.
- **Bu aralıklar fazla dar olabilir.** Kısmen ve kararsızdan yalnız dörder parça kontrol edildi. Açıkların 0 / 12'si kapalı çıktı, bu yine de gerçek oranın %22'ye kadar olmasıyla bağdaşır; kararsızlarda 0 / 4 için bu sınır %53'tür.
- **Kararın bozulma noktası:** S7'nin kapatmadığı 86 kontrolsüz parçadan 3'ü gerçekte kapalıysa ve başka hiçbir etiket değişmezse oran 18 / 23 = %78 olur, ek şart tutmaz.
- Kuzey'in tek bakışı da hatasız değildir. Bağımsız ikinci bir insan bakmadı.

## 10.2 Ne söylenebilir, ne söylenemez?

- Söylenebilir: İslahiye'de S7, 15 m kuralına göre açık yolları yarısından az yanlış kapatıyor ve kapalı yolların hepsine en azından uyarı veriyor.
- Söylenemez: S7'nin "belirsiz" dediği yolların geçilebilir olduğu; kuralın başka ilçede aynı sonucu vereceği. Kahramanmaraş sonucu Bölüm 12'de.

---

# 11. KAHRAMANMARAŞ ÖLÇÜMÜ: YÖNTEM (2026-12-24, ölçümden ÖNCE yazıldı; sonuç Bölüm 12'de)

**Bu ölçümün sonucu kuralı değiştirmez, yalnız raporlanır.** Kural (S7), eşik (0,60) ve ölçüler (9,4 m, 3,5 m, 15 m, 50 m) sonuç ne çıkarsa çıksın aynı kalır. Sonuç kötü çıkarsa o da olduğu gibi yazılır.

- **Ne zaman:** Yusuf da onaylayıp K-19 `KARARLAR.md`'ye yazılınca, bir kez. Komut: `python -m scripts.maras_s7_olc --onay K-19`. Karar satırı yoksa ya da ölçüm dosyası varsa betik çalışmayı reddeder.
- **Yol ağı:** 5 Şubat 2023 haritası, saha kutusunun her yandan 1 km genişletilmiş hâli. 25 m ve S7 **aynı** geniş ağda ölçülür.
- **Çiftler:** `scripts/model_rota_etkisi.py` ile aynı 1000 kavşak çifti (tohum 0, dar ağdan seçilir). Geniş ağda bulunmayan kavşak en yakın kavşağa taşınır, sayısı yazılır.
- **Hasar:** yalnız model işaretleri (`data/model_isaret/maras.geojson`). 0,50–0,60 arası işaretler iki kuralda da belirsizdir, bu yüzden 25 m'de de belirsiz yoldan geçen rota çıkabilir. Fay ve sıvılaşma katılmaz (önceki Kahramanmaraş ölçümleriyle aynı).
- **Rota:** en kısa rota (uzunluk + gecikme, değişmeyen `edge_cost`). "En güvenli" rota ölçülmez.

**Yazılacak sayılar (iki kural yan yana):**

| Ölçü | Tanım |
|---|---|
| Tamamen açık rota | Rota var ve hiç belirsiz yoldan geçmiyor. Kaçının saha dışından geçtiği altına yazılır: orada hasar bilinmediği için onlara "açık" denemez |
| Belirsiz yoldan geçen rota | Rota var ve en az bir belirsiz yoldan geçiyor |
| Rotasız çift | Açık ya da belirsiz yoldan hiç rota yok. Bu üç sayının toplamı 1000'dir |
| Ortalama uzama | Hasarsız geniş ağdaki rotaya göre fark (m), yalnız iki kuralda da rotası olan çiftlerde |
| Kapanan yol | Çift yönlü yol bir kez. Kaçının 25 m yakınında BRIGHT'a göre gerçek yıkık bina olduğu ayrıca yazılır |
| Saha dışından geçen rota | En az bir parçası saha kutusunun dışında olan rota |

**Sınırlar:** yakınında yıkık bina olması yolun gerçekten kapalı olduğunu göstermez, yolların gerçek durumu bilinmiyor. Tek saha. Eski %31,1 (dar ağ, 25 m) ve %63,8 (geniş ağ, 25 m) sonuçları bilinirken yazıldı; S7'nin Kahramanmaraş sonucuna bakılmadı.

**Önceden görülmesin diye:** web sayfasında S7, Kahramanmaraş için ölçüme kadar kilitliydi (kilit ölçümden sonra kaldırıldı). Betik yalnız sahte veriyle denendi (`tests/test_maras_s7_olc.py`).

---

# 12. KAHRAMANMARAŞ SONUCU (2026-12-24, bir kez ölçüldü; K-19)

K-19 yazıldıktan sonra (`be4c4f7`) ölçüm bir kez çalıştırıldı, sonuç hemen kaydedildi (`6f1ef15`). Kural ve sayılar değiştirilmedi. Tam çıktı: `logs/maras_s7_olcum.md`.

| Ölçü | 25 m (eski kural) | S7 |
|---|---|---|
| Belirsiz yoldan geçmeyen rota | 432 / 1000 (%43,2) | 412 / 1000 (%41,2) |
| — bunlardan saha dışından geçen (hasar bilinmiyor) | 238 | 201 |
| — bunlardan tamamı saha içinde kalan: **işaretlere göre açık** | **194** (%19,4) | **211** (%21,1) |
| Belirsiz yoldan geçen rota | 206 / 1000 (%20,6) | 484 / 1000 (%48,4) |
| Rotasız çift | 362 / 1000 (%36,2) | 104 / 1000 (%10,4) |
| Saha dışından geçen rota, toplam | 343 / 638 (%53,8) | 472 / 896 (%52,7) |
| Ortalama uzama (iki kuralda da rotası olan 638 çift) | 376,5 m | 247,7 m |
| Kapanan yol | 154 / 5150 | 66 / 5150 |
| — 25 m yakınında gerçek yıkık bina olan | 130 / 154 (%84,4) | 61 / 66 (%92,4) |
| Belirsiz yol | 32 / 5150 | 88 / 5150 |

"İşaretlere göre açık" satırı betiğin sayılarından çıkarmayla bulundu (432 − 238, 412 − 201).

**Kontrol tuttu:** 25 m sütununda rotası olan çift 432 + 206 = 638, önceki S0+S6 sonucuyla (%63,8) aynı. Kapanan yol da aynı (154). Aynı kalmayan iki sayı farklı tanımlıdır: ortalama uzama önce dar ağda da rotası olan 311 çiftte ölçülmüştü (77 m), burada 638 çiftte. Saha dışından geçen rota 339 yerine 343, çünkü artık kavşağa değil yol parçasına bakılıyor ve 0,50–0,60 işaretlerin gecikmesi de hesapta.

## 12.1 Ne anlama geliyor?

- **S7 rotasız çifti 362'den 104'e indirdi.** Ama kazanılan rotaların neredeyse hepsi belirsiz yoldan geçiyor (206 → 484).
- **İşaretlere göre açık rota neredeyse aynı kaldı:** 194 → 211. Belirsiz yoldan geçmeyen rota ise 432'den 412'ye düştü. "S7 ile rotaların %90'ı açık" demek YANLIŞTIR.
- **S7'nin kapattığı yollar daha isabetli:** %92,4'ünün yanında gerçek yıkık bina var, 25 m'de %84,4. Bu, o yolların gerçekten kapalı olduğunu göstermez.
- Rotaların yarısından fazlası iki kuralda da saha dışından geçiyor. Orada hasara bakılmadı.

## 12.2 Sınırlar

- Yolların gerçek durumu bilinmiyor. S7'nin Kahramanmaraş'ta kaç kapalı yolu kaçırdığı ölçülmedi.
- Tek saha, tek görüntü (11 Şubat 2023). Yıkıkların yaklaşık üçte birini model kaçırıyor, bu yollar iki kuralda da işaretsiz kalabilir.

## 12.3 Uygulama

Ölçümden sonra S7, modelin işaretlediği binalar için varsayılan oldu (`dr/model_isaret.py`, web, `scripts/run_pipeline.py`). 25 m seçenek olarak duruyor (`kural="25m"`, `--kural 25m`). EMSR blokları 25 m'de kaldı, AOI17 4270 / 4522 m aynı.
