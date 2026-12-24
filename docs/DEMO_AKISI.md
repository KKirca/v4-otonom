# Gösterim akışı (5 dakika, internetsiz çalışır)

## Prova sonucu (2026-12-24, Kuzey'in bilgisayarı, ağ tamamen kapalı, 3 kez)

| Adım | 1. | 2. | 3. |
|---|---|---|---|
| Sunucu açılışı | 1,3 sn | 1,3 sn | 1,3 sn |
| İlk bölge (AOI17) hazır, baştan | 2,1 sn | 2,1 sn | 2,2 sn |
| AOI04 (en büyük bölge), ön hazırlık bitince | 0,5 sn | 0,5 sn | 0,5 sn |
| Rota hesabı, en uzunu (AOI04) | 0,8 sn | 0,7 sn | 0,6 sn |

- Önceden AOI04 bugünkü haritayla 8,7 sn sürüyordu, deprem günü haritasıyla internetsiz 60 sn sonra hata veriyordu. Şimdi sunucu bölgeleri açılışta arka planda hazırlıyor, eksik harita da bu bilgisayara indirildi.
- **Sayfa açıldıktan sonra yarım dakika bekleyin**, sonra bütün bölgeler hemen açılır.
- Başka bilgisayarda AOI04 deprem günü haritası için bir kez internet gerekir.

## Gösterimden önce

1. Masaüstündeki "Deprem sonrası rota" simgesine çift tıklayın ya da `bash web/baslat.sh` yazın. Tarayıcı kendiliğinden açılır.
2. Yarım dakika bekleyin. Üç bölgeyi (AOI17, AOI16, Kahramanmaraş) birer kez açıp kapatın.
3. Yedekleri ayrı pencerede hazır tutun: `outputs/emsr_AOI17_R25.png`, `outputs/yol_kapatma_karsilastirma.png`, `outputs/son_olcum_maras.png`.

## Akış

| Süre | Ne tıklanacak | Ne söylenecek |
|---|---|---|
| 0:00 | Sayfa açık, AOI17, bugünkü harita | "Depremden sonra yardım aracı hangi yoldan gitsin? Kırmızı yollar yıkılmış bina yüzünden kapalı, turuncular gecikmeli. Bu bölgede hasarı uzmanlar işaretledi: Copernicus EMSR648." |
| 0:40 | **Örnek A–B** | "Hasar yokken rota 4270 metreydi, şimdi 4522 metre. Program kapalı yoldan kaçtı. Burada yapay zekâ yok; rota kısmını modelden ayrı sınadık." |
| 1:20 | Bölge: **AOI16**, harita: **Deprem günü** → **Örnek A–B** | "Mor yollar fay kırığı yüzünden kapalı. Mavi en kısa rota 4812 metre ama 250 metresi belirsiz yoldan geçiyor. Yeşil rota 940 metre daha uzun ve belirsiz yola hiç girmiyor. Kararı insana bırakıyoruz." |
| 2:20 | Bölge: **Kahramanmaraş (model)**, **Deprem günü** | "Burada uzman haritası yerine kendi modelimiz var: uydu fotoğrafına bakıp yıkık binaları işaretledi. Siyah yolları o kapattı. Sarı uyarıya dikkat: bu işaret kesin değil." |
| 3:00 | **Örnek A–B** | "Açık rota yok. Program rota uydurmuyor, en az temizlik isteyen geçişi gösteriyor: 7 kapalı parça, 350 metre." |
| 3:30 | `outputs/yol_kapatma_karsilastirma.png` | "Çiftlerin %69'unda böyle oluyor. Nedenini araştırdık: gerçek yıkık binaları versek de rota kalmıyor. Demek ki asıl sorun modelde değil, 'yıkık binaya 25 metreden yakın yol kapanır' kuralında. Bir de sahanın kenarında yol ağını kesiyoruz." |
| 4:20 | `outputs/yol_kapatma_karsilastirma_2.png` (isteğe bağlı canlı: Bölge **İslahiye (model)**, kural **S7**) | "Yolun genişliğine ve Elbistan'da ölçülmüş enkaz mesafesine bakan yeni bir kural seçtik: S7. 181 yeni yolda kapalı 20 yolun 18'ini kapattı, 2'sine yalnız belirsiz dedi. Etiketleri yapay zekâ verdi, 39'unu insan kontrol etti. Kural henüz varsayılan değil." |
| 4:45 | — | "Özet: rota kısmı çalışıyor. Model yardımcı bilgi veriyor. İşaret olmaması yolun açık olduğu anlamına gelmez." |

"Çiftlerin %69'u" Kahramanmaraş'taki 1 km karede ölçüldü (`logs/model_rota_etkisi.md`); şekil İslahiye'den. Sorulursa söyleyin.

## Bozulursa

| Belirti | Yapılacak |
|---|---|
| Harita altlığı gelmiyor, yollar gri | Beklenen durum, internet yok. Rota aynı çalışır, devam edin. |
| "Sunucuya ulaşılamadı" | Siyah pencere kapanmıştır. Simgeye yeniden çift tıklayın, sayfayı yenileyin (yaklaşık 2 sn). |
| "Bölge yükleniyor" uzun sürüyor | AOI17'ye dönün. AOI04 ilk yarım dakikada yavaştır. |
| "Yol haritası alınamadı" | O bölgenin haritası bu bilgisayarda yok. Başka bölge seçin. |
| "Address already in use" | Eski sunucu açık kalmış: tarayıcıda http://127.0.0.1:5000 adresini açın, çalışır. |
| Haritaya yanlış yere tıklandı | "Noktaları sil", sonra "Örnek A–B". |
| Bilgisayar tamamen takıldı | Hazır resimlerle devam edin, sayılar yukarıdaki tabloda. |
