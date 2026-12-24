# Yol kapatma kuralı: neden, seçenekler, öneri

**Bölüm 0–3 ölçümden ÖNCE yazıldı ve gönderildi. Sonuçlar Bölüm 4'ten başlar.** Varsayılan kural (K-18, R = 25 m) bu çalışmada değişmez.

## 0. Soru

K-18 ile Kahramanmaraş'ta rastgele çiftlerin %68,9'unda açık rota kalmadı. Kural kaba mı, yoksa sonuç gerçek mi? "Açık rota kalsın" diye bir hedef **yoktur**. Açık rota oranı yalnız raporlanır, seçimde kullanılmaz.

## 1. Etiketler (kurallara bakılmadan önce verildi)

- **Bu etiketleri bir yapay zekâ (Claude) verdi. Kuzey bir bölümünü ayrıca kontrol edecek** (`outputs/yol_kontrol/yol_kontrol.html`). Kontrol bitene kadar etiketler ve öneri geçicidir.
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
