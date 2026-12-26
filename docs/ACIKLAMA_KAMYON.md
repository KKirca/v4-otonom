# Otonom kamyon simülasyonu: sade anlatım

**Kısa sonuç:** Kamyon basit şehirlerde 150 koşunun 150'sini, CARLA'da 30 koşunun 29'unu geçti. Kahramanmaraş'ın gerçek yol ağında hasar modelinin işaretleriyle 20 çiftin 20'sinde, işaretler olmadan 15'inde hedefe vardı; işaretsiz kip önceden yazılan eşiğin (17) altında **kaldı**. Son kodla 220 koşuda çarpışma olmadı. Bunların hepsi simülasyondur.

## Ne yapar
1. Rota programından bir yol alır.
2. O yolda kendi kendine sürer (en çok 30 km/sa).
3. Önüne enkaz çıkarsa lidarıyla görür. Sığıyorsa yanından yavaşça geçer.
4. Sığmıyorsa 14 saniye bekler (belki geçici bir engeldir), dar yerde manevra dener.
5. Yine olmazsa yolu **kapalı** diye bildirir, geri çıkar, yeni rota alır ve devam eder.
6. Gidecek yol kalmadıysa bunu söyler ve durur.

## Kamyon ne bilir, ne bilmez
| Bilir | Bilmez |
|---|---|
| Yol haritasını | Enkazın nerede olduğunu |
| Yaklaşık konumunu (uydu, 0,3 m hatalı) | Bir noktanın bina mı, taş mı, insan mı olduğunu |
| Lidarın ölçtüğü uzaklıkları | Hangi yolun gerçekte kapalı olduğunu |

## Nasıl çalışır
- **Görme:** Lidar her taramada yaklaşık 30 bin nokta verir. Program zemini ayırır, kalan çıkıntıları engel sayar ve bir haritaya işler. Boş yerde birden beliren şey hareketli sayılır (yaya, araç).
- **Yol çizme:** Rotanın köşeli çizgisi, kamyonun dönebileceği yumuşak bir çizgiye çevrilir.
- **Kaçınma:** Saniyede 5 kez yüzlerce küçük yol denenir; engele değmeyen en rahatı seçilir.
- **Manevra:** Hiçbiri olmazsa ileri-geri manevra aranır.
- **Yeni rota:** `dr/routing.py`'nin maliyetiyle hesaplanır. Kamyonun dönemeyeceği kadar keskin dönüşler elenir.

Sürüş kodunun tamamı bu proje için yazıldı. CARLA'nın hazır sürücüsü, Autoware ya da Nav2 kullanılmadı. Seçimlerin nedenleri: `sim/TASARIM.md`.

## Nerede denendi
| Ortam | Ne | Sonuç |
|---|---|---|
| Rastgele şehirler, birinci sınav | Eski kod; sürüş, enkaz, kapalı yol | 30 / 30, 70 / 70, 49 / 50 |
| Rastgele şehirler, ikinci sınav | Düzeltilmiş kod | 30 / 30, 69 / 70, 50 / 50 |
| Rastgele şehirler, son kod | Sürüş, enkaz, kapalı yol | **30 / 30, 70 / 70, 50 / 50** |
| CARLA, ilk ölçüm | Sürüş, enkaz, kapalı yol | 10 / 10, 10 / 10, 9 / 10 (1 çarpma) |
| CARLA, son kod | Aynı | **10 / 10, 10 / 10, 9 / 10** (çarpma yok) |
| Kahramanmaraş, ilk ölçüm | İşaretsiz / bütün zincir | 11 / 20, 12 / 20 (ikisi de kaldı) |
| Kahramanmaraş, son kod | İşaretsiz / bütün zincir | **15 / 20 (kaldı), 20 / 20 (geçti)** |

Ölçütler ve senaryolar ölçümden önce yazılıp gönderildi (`sim/OLCUTLER.md`). Ayrıntılı tablolar: `sim/SONUCLAR.md`.

## Hasar modeli işe yaradı mı
Aynı 20 başlangıç ve hedef, iki kez sürüldü:

| | Modelsiz | Modelle (bütün zincir) |
|---|---|---|
| Hedefe vardı | 15 | 20 |
| Yolda rastlanan kapalı yol | 71 | 20 |

Modelsiz kalan 5 koşuda kamyon 8–11 kapalı yolu tek tek kendisi buldu ve süresi (25 dakika) doldu.

Dikkat:
- 20 çift azdır; bu fark kesin kanıt sayılmaz.
- Zincirdeki 20 koşunun 6'sında işaretlere göre hiç yol kalmadı. Kamyon son çare olarak modelin kapattığı yolları denedi ve geçti. Yani model bazı açık yolları da kapatıyor.
- Kolay çiftlerde modelle gidilen yol biraz daha uzun (ortalama 1522 m, modelsiz 1205 m).

## Örnek bir yolculuk (Kahramanmaraş, çift 2005)
Rota alındı → 154. saniyede enkaz görüldü → 168. saniyede "yol kapalı" (en geniş boşluk 1,6 m) → 80 m geri çıkıldı → yeni rota → 281. saniyede hedefe varıldı.

## Neye güvenmemeli
- **Bu bir simülasyondur.** Gerçek kamyonda hiçbir şey denenmedi.
- Kahramanmaraş'ta yolların ve yıkılan binaların yeri gerçek, ama **enkazın yola ne kadar yayıldığı varsayım** (bina başına 1–9,4 m arası rastgele). Geçme oranları gerçek şehir için bir tahmin değildir.
- Kamyon bazen geçebileceği yolu da kapalı sanıyor. Ölçümden sonra CARLA'da bir geliştirme senaryosunda (enkaz 3) bunu gördük; düzeltilmedi.
- Karşıdan gelen trafik, kalabalık, çukur, çöken yol, sarkan kablo, yağmur ve gece yok.
- Lidar gürültüsü ve konum hatası varsayımdır.
- Çok dar yerlerde kamyon enkaza 10 cm'ye kadar yaklaşabiliyor. Gerçek araçta bu pay yetmez.
- Kamyon "geçilir" dediği yerden yalnız sığdığı için geçer; yolun sağlam olduğunu bilmez.

## Nasıl çalıştırılır
`sim/README.md`. Videolar ve resimler bu bilgisayarda `outputs/sim/` klasöründe, git'te yok.
