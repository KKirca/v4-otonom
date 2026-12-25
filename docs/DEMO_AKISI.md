# Gösterim akışı (5 dakika, internetsiz çalışır)

## Prova sonucu (2026-12-25, Kuzey'in bilgisayarı, sunucu ve tarayıcı ağsız, 3 kez, her seferinde yeni sunucu)

| Ölçü | 1. | 2. | 3. |
|---|---|---|---|
| Sunucu açılışı | 1,3 sn | 1,3 sn | 1,2 sn |
| İlk bölge (AOI17) hazır, baştan | 2,2 sn | 2,1 sn | 2,1 sn |
| AOI16'ya geçiş | 0,1 sn | 0,1 sn | 0,1 sn |
| Kahramanmaraş (model), S7 | 0,2 sn | 0,2 sn | 0,2 sn |
| Kural 25 metreye çevrilince | 0,7 sn | 0,7 sn | 0,7 sn |
| AOI04 (en büyük bölge), ön hazırlık bitince | 0,6 sn | 0,6 sn | 0,6 sn |
| Rota hesabı, en uzunu (AOI04) | 0,7 sn | 0,9 sn | 0,7 sn |

- Üç provada bütün metreler ve yazılar aynı çıktı, aşağıdaki akışla uyuşuyor. Bütün bölgelerin ön hazırlığı 27 sn sürdü.
- Önceden AOI04 bugünkü haritayla 8,7 sn sürüyordu, deprem günü haritasıyla internetsiz 60 sn sonra hata veriyordu. Şimdi sunucu bölgeleri açılışta arka planda hazırlıyor, eksik harita da bu bilgisayara indirildi.
- **Sayfa açıldıktan sonra yarım dakika bekleyin**, sonra bütün bölgeler hemen açılır.
- Başka bilgisayarda AOI04 deprem günü haritası için bir kez internet gerekir.

## Gösterimden önce

1. Masaüstündeki "Deprem sonrası rota" simgesine çift tıklayın ya da `bash web/baslat.sh` yazın. Tarayıcı kendiliğinden açılır.
2. Yarım dakika bekleyin. Üç bölgeyi (AOI17, AOI16, Kahramanmaraş) birer kez açıp kapatın.
3. Yedeği ayrı pencerede hazır tutun: `outputs/demo_yedek/` (her adımın numaralı resmi, 45 saniyelik `demo.mp4`; tarayıcıda açmak için `demo.webm`; sıra `0_SIRA.txt`).

## Akış

| Süre | Ne tıklanacak | Ne söylenecek |
|---|---|---|
| 0:00 | Sayfa açık, AOI17, bugünkü harita | "Depremden sonra yardım aracı hangi yoldan gitsin? Kırmızı yollar yıkılmış bina yüzünden kapalı, turuncular gecikmeli. Bu bölgede hasarı uzmanlar işaretledi: Copernicus EMSR648." |
| 0:40 | **Örnek A–B** | "Hasar yokken rota 4270 metreydi, şimdi 4522 metre. Program kapalı yoldan kaçtı. 676 metresi belirsiz yoldan geçiyor, sayfa bunu da söylüyor. Burada yapay zekâ yok; rota kısmını modelden ayrı sınadık." |
| 1:20 | Bölge: **AOI16**, harita: **Deprem günü** → **Örnek A–B** | "Mor yollar fay kırığı yüzünden kapalı. Mavi en kısa rota 4812 metre ama 250 metresi belirsiz yoldan geçiyor. Yeşil rota 940 metre daha uzun ve belirsiz yola hiç girmiyor. Kararı insana bırakıyoruz." |
| 2:20 | Bölge: **Kahramanmaraş (model)**, **Deprem günü** (kural kendiliğinden S7) | "Burada uzman haritası yerine kendi modelimiz var: uydu fotoğrafına bakıp yıkık binaları işaretledi. Siyah yolları o kapattı, sarı noktalı yollar belirsiz. Kesikli çerçevenin dışında hasar bilinmiyor. Sarı uyarıya dikkat: bu işaret kesin değil." |
| 3:00 | **Örnek A–B** | "Mavi rota 2010 metre, ama 630 metresi belirsiz, 560 metresi saha dışından. Yeşil rota 3570 metre: belirsiz kısmı 109 metreye iniyor ama 2552 metresi saha dışında. Program ikisine de açık demiyor, sahadan doğrulayın diyor." |
| 3:30 | Kural: **25 metre (eski kural)** → **Örnek A–B** | "Eski kuralımız yıkık binaya 25 metreden yakın her yolu kapatıyordu. Aynı iki nokta arasında rota kalmıyor: 7 engel, 350 metre, numaralarıyla listede. Çiftlerin %69'unda böyleydi. Gerçek yıkık binaları versek de rota kalmıyordu, yani asıl sorun modelde değil kuraldaydı." |
| 4:20 | `outputs/demo_yedek/7_yeni_kural_islahiye.png` | "Yeni kural S7 yolun genişliğine ve Elbistan'da ölçülmüş enkaz mesafesine bakıyor. İslahiye'de kapalı 20 yolun 18'ini kapattı, 2'sine yalnız belirsiz dedi. Kahramanmaraş'ta bir kez ölçtük: rotasız çift 1000'de 362'den 104'e indi. Ama rotaların 484'ü belirsiz yoldan geçiyor. İşaretlere göre açık rota 194'ten 211'e çıktı, yani neredeyse aynı." |
| 4:45 | — | "Özet: rota kısmı çalışıyor. Model yardımcı bilgi veriyor. İşaret olmaması yolun açık olduğu anlamına gelmez." |

"Çiftlerin %69'u" Kahramanmaraş'taki 1 km karede, dar yol ağında ölçüldü (`logs/model_rota_etkisi.md`). 362 → 104 karşılaştırması 1 km geniş yol ağındadır (`logs/maras_s7_olcum.md`); ikisi doğrudan karşılaştırılmaz. Şekil İslahiye'den. Etiketleri yapay zekâ verdi, 181'in 39'unu insan kontrol etti. Sorulursa söyleyin.

## Bozulursa

| Belirti | Yapılacak |
|---|---|
| Harita altlığı gelmiyor, yollar gri | Beklenen durum, internet yok. Rota aynı çalışır, devam edin. |
| "Sunucuya ulaşılamadı" | Siyah pencere kapanmıştır. Simgeye yeniden çift tıklayın, sayfayı yenileyin (yaklaşık 2 sn). |
| "Bölge yükleniyor" uzun sürüyor | AOI17'ye dönün. AOI04 ilk yarım dakikada yavaştır. |
| "Yol haritası alınamadı" | O bölgenin haritası bu bilgisayarda yok. Başka bölge seçin. |
| "Address already in use" | Eski sunucu açık kalmış: tarayıcıda http://127.0.0.1:5000 adresini açın, çalışır. |
| Haritaya yanlış yere tıklandı | "Noktaları sil", sonra "Örnek A–B". |
| Sayfa hiç açılmıyor | `outputs/demo_yedek/demo.mp4` ya da oradaki numaralı resimler, sayılar yukarıdaki tabloda. |
