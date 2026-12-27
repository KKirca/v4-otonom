# Jürinin sorabileceği en zor sorular ve dürüst cevaplar

**1. Bu gerçek bir araçta çalışır mı?**
Bilmiyoruz. Yalnız simülasyonda denendi. Gerçek araca geçmek için en az şunlar gerekir: gerçek lidar ve GPS verisiyle sınama, kapalı alanda güvenlik sürücüsüyle deneme, yedekli fren. Biz "simülasyonda, şu senaryolarda çalıştı" diyoruz.

**2. 0 çarpma demek "hiç çarpmaz" demek mi?**
Hayır. Her türden 500 yolculukta 0 çarpma, çarpma olasılığının büyük ihtimalle %0,6'nın altında olduğunu söyler. Bu, gerçek bir araç için çok yüksek bir orandır; binlerce kat daha fazla deneme gerekir.

**3. Uydu zaten hangi yolun kapalı olduğunu söylüyor. Kamyonun ne katkısı var?**
Uydu yanılıyor. Ölçümde işaretlediği binaların yarısı kadarı gerçekten yıkıktı, yıkıkların üçte birini de kaçırdı. Kamyon bir yolu görünce bilgiyi düzeltiyor: kapalıysa kapatıyor, yanlış kapatılmışsa açıyor.

**4. Yeni rota yönteminiz ne kazandırdı?**
Gerçek yıkık binalarla sınayınca kesin bir kazanç görmedik. Kahramanmaraş'taki gerçek yıkıklar ve modelin gerçek işaretleriyle 1000 yolculuk koştuk: yeni yöntem uydusuz sürüşten 14 saniye hızlı ile 13 saniye yavaş arasında çıktı, yolların az kapandığı durumda (%30) kesin olarak yavaştı. Rastgele ürettiğimiz dünyalarda S7 kuralından 13–46 saniye iyiydi, ama gerçek hasarla bu tekrarlanmadı. Bu, tek şehir ve tek deprem. Yöntemin sağlam kalan yanı şu: kamyon bir yolu görünce yanlış bilgiyi düzeltiyor ve hep bir yol buluyor (1000/1000 varış).

**5. Daha önce 34 saniye demiştiniz. Ne değişti?**
Benzetimimizde hata vardı. Etiketler "bu yol kapalı mı?" diye verilmişti, biz zarı her yıkık bina için ayrı atıyorduk. Birkaç yıkığı olan yol fazla kapanıyordu. Zarı yol başına atınca aynı yolculuklarda fark küçüldü (400 yolculukta −28'den −2'ye). Hatayı kendimiz bulup düzelttik. Sonra gerçek yıkık binalarla da sınadık, orada kazanç hiç görünmedi. Yani 34 saniye bir benzetim hatasının ürünüydü, artık söylemiyoruz.

**6. Dünyaları siz ürettiniz. Kendi yönteminize göre ayarlamış olamaz mısınız?**
Haklı bir kuşku. Üretici ile kamyon aynı yanılma oranlarını kullanıyor, bu kamyona avantajdır. Bunu sınadık: kamyona yolların kapanma oranını yanlış verdik (gerçekte %30–70, kamyonun sandığı %30–70, 25 çift). O rastgele dünyalarda kesin bir kayıp çıkmadı. Ama kuşkunuz yerindeymiş: gerçek yıkık binalarla koşunca kazanç kayboldu, bir durumda da kayıp çıktı.

**7. S7 kuralını kötü göstermek için mi 1 km'lik kare seçtiniz?**
S7'nin yolculukların yarısını "yol yok" diye bitirmesinde küçük kare ve kamyonun dönemediği kavşaklar etkili; daha geniş haritada oran düşer. Bu yüzden asıl karşılaştırmayı S7'nin düzeltilmiş haliyle yaptık: yol kalmazsa işaretleri bırakıyor ve hiç takılmıyor.

**8. Kamyon GPS'i yanlışsa ne olur?**
İlk turda en büyük açığımızdı: konum 0,6 m kayınca 20 yolculuğun 12'si yoldan taşıyordu. Şimdi kamyon kaldırımı görüp yerini düzeltiyor. Son sürümde, konum hatası verilen 90 yolculuğun 90'ı vardı (düzeltme kapalıyken 29'u); CARLA'da 25/25. Kaldırım hiç yoksa düzeltme çalışmaz.

**9. Kaldırım yoksa ya da enkazla kaplıysa?**
Hafif simülatörde yolun üçte birinde kaldırımı hiç göstermedik, yine çalıştı. Bütün sokakta kaldırım ya da asfalt kenarı yoksa kamyon GPS'e ve tekerlek ölçümüne kalır; orada güvenilir değildir.

**10. İnsanı enkaz sanırsa?**
CARLA'da 40 insan ve araç senaryosunda çarpma olmadı, insan yüzünden "yol kapalı" denmedi. **Ama dördüncü turda, hafif benzetimde bir yayaya iki kez çarptı:** "dur" denince fren zayıf kalıyordu. Düzelttik (tam fren), sonraki 240 koşuda çarpma olmadı. En dar durumda yayadan 0,8 m önce durdu; bu pay hâlâ küçük. (Geliştirirken bir kez dendi: ayakları alçak enkaz sanmıştı. Düzeltip yeniden sınadık.) Ama ayrım yalnız lidarla, boy ve hareketle yapılıyor. **Yatan insan için daha önce "çarpmaz" demiştik; yanlıştı.** Kuzey ayrı bir yaya sınavı yazdı ve kamyon yatan insana çarptı: hafif simülatörün bağlantısı alçak noktaları beyne hiç vermiyordu, eski sınavlarda da yatan insan yoktu. Son turda düzelttik; sonuçlar [RAPOR5.md](RAPOR5.md) içinde. Kamyon hâlâ cismin insan olduğunu **bilmiyor**; yerde insan boyunda alçak bir şey görünce "insan olabilir" deyip uzağından ve yavaş geçiyor ya da duruyor.

**11. Neden yapay zekâ ile sürmüyor?**
Bilerek. Kurallarla sürüş, neden durduğunu açıklayabilir; panelde bunu tek cümleyle söylüyor. Yapay zekâ yalnız uydu fotoğrafında hasar bulurken var.

**12. Gerçek boy kamyon Kahramanmaraş'ın her sokağına girer mi?**
Hayır. Haritadaki yol genişliği varsayımıyla 7,9 metrelik kamyon, kavşaklardaki dönüşlerin %55'ini tek seferde yapamıyor; merkezde girip çıkabildiği yol çok az. 5,2 metrelik araç yolların yarısına giriyor. "Hangi mahalleye hangi araç" haritası bu yüzden işe yarar. Gerçek sürücü manevrayla daha çok yere girebilir.

**13. Hangi fikirleriniz işe yaramadı?**
Üç fikirden ikisi: yan sokağa bakmak süreyi kısaltmadı, varış saati aralığı fazla genişti. "Hangi yolu önce açalım" için yazdığımız karmaşık yöntemi de "en işlek yolu aç" kuralı geçti. Sağlamlık için denediğimiz üç düzeltme de kazandırmadı. Hepsi raporda.

**14. Sınavı geçene kadar tekrar tekrar mı denediniz?**
Ölçütler koddan önce yazılıp kaydedildi, sınav senaryoları ayar yaparken kullanılmadı. Üç sınav ilk seferde kaldı: konum düzeltme, alçak enkaz ve "yan sokağa bakma" fikri. Düzeltip yeni senaryolarla yeniden girdik. İlk sonuçlar da dosyada duruyor.

**15. En zayıf noktanız ne?**
Gerçek dünya. Hasar dünyaları benzetim, zemin düz, yol genişlikleri varsayım, hava hep iyi. En çok neye güvenmeyin diye sorarsanız: saniye cinsinden kazançlara. Yön (hangi yöntem daha az takılıyor) saniyelerden daha güvenilir.

## Üçüncü turdan sonra eklenen sorular

**16. İki ayrı sistem yazdınız. Hangisi daha iyi?**
İkisini aynı hakemle, aynı kamyonla, birbirimizin senaryolarında yarıştırdık. Konum hatası küçükken başa başlar. Konum yarım metreden fazla kaydığında Yusuf'un sistemi yolun içinde daha iyi kalıyor, çünkü yerini kaldırımdan düzeltiyor. Bu bilgiyi (kaldırım noktalarını) yalnız onun beyni aldı; yani algılayıcılar tam aynı değildi. Hedefe varma sayıları yakın: son sınavda 239 ve 236 (240'ta). İlk sokak kapalıyken ve yokuşta Kuzey'in yöntemi daha iyi. Bu yüzden iki sistemin iyi parçalarını birleştirdik ([BIRLESIM.md](BIRLESIM.md)).

**17. Hakemi de siz yazdınız. Tarafsız mı?**
Kamyonun hareket modeli iki projedekinin tam ortası. Lidar benzetimi Kuzey'in, kaldırım benzetimi Yusuf'un kodundan. Kaldırım noktaları yalnız Yusuf'un beynine verildi; bunu ilk raporda yanlış yazmıştık, düzelttik. Ölçütleri koşmadan önce yazıp kaydettik. Yine de üçüncü bir kişinin yazdığı hakem daha iyi olurdu.

**18. Büyük yardım kamyonu Kahramanmaraş'ın sokaklarına girebilir mi?**
Tek hamlede dönmek zorundaysa 7,9 metrelik kamyon yolların yalnız %6'sına girip çıkabiliyor. İleri-geri manevrayla bu %32'ye çıkıyor. Bu yalnız geometridir: park etmiş araç ve enkaz hesaba katılmadı. Yani merkezde yine küçük araç gerekir.
