# Engeller
- **PLAN_KUZEY.md yok (2026-12-26).** Ev klasörünün tamamı, Drive (ad ve son değişenler) ve iki deponun git geçmişi arandı. Yedek: mesajdaki talimattan `sim/PLAN.md` yazıldı. "Plandaki pip paketleri" listesi bilinmiyor; yalnız gerekenler kuruldu: carla, numpy, scipy, shapely, matplotlib, networkx, opencv-python-headless, pytest.
- **CARLA ekran kartını kullanmadı.** `CarlaUE4.sh` olduğu gibi başlatılınca kartta 14 MB, işlemcide %210 kullanım vardı. Çözüm: `VK_ICD_FILENAMES` ile NVIDIA Vulkan sürücüsü ve `-prefernvidia` (kartta yaklaşık 5 GB). Sistem ayarı değişmedi.
- **Disk.** Arşiv açılınca 20,3 GB, boş yer 21 GB idi. Hata ayıklama dosyaları (`*.debug`, `*.sym`) ve `HDMaps` açılmadı; sürüş için gerekmiyorlar. Arşiv açıldıktan sonra silindi.
- **`carla` ortamına osmnx de kuruldu**, çünkü `dr.routing` onu içe aktarıyor. "Plandaki pip paketleri" listesi elde olmadığı için bu, gereken en küçük kurulum olarak seçildi.
- **CARLA'nın kamyonu daha geniş.** Uygun kamyon 2,9 m (basit ortamda 2,5 m); bu yüzden CARLA'da enkazın yanındaki boşluk 4,0–4,8 m alındı.

# Ortak düzende çıkanlar (26 Aralık, `kamyon-ortak`)

## 1. CARLA enkaz 3: "geçilebilir yol kapalı sanılıyor" (çözüldü, ilk denemede)
- **Görülen:** Eski ayarla iki yineleme de "kapalı, 3,3–3,4 m boşluk" deyip durdu. Hakem 4 m'den geniş yer olduğunu söylüyordu.
- **Neden:** Kamyonun engel haritasında sağdaki enkazdan başka, solda yola 1,3 m taşan bir cisim vardı. Orada duran bir lidarla bakıldı: yola yerden **3,6 m yükseklikte ağaç dalı** sarkıyor. İtfaiye aracı **3,83 m** yüksek. Sürücü doğru gördü; "geçilebilir" bilgisi ağacı saymadığı için yanlıştı.
- **Çözüm:** Algı değişmedi, çünkü tavanı düşürmek kamyonu dala sürerdi. Ortak düzenin CARLA senaryo üreticisi yolun üstünü önceden tarar (`sim/ortak_carla.py`, `ust_temiz`) ve dal sarkan yere enkaz koymaz. Eski senaryo ve eski sonuç aynen durur.
- **Kalan sınır:** Yumuşak yaprak ile sert cisim ayrılmıyor; ikisi de engel sayılıyor.

## 2. Yerinde dönüşten sonra kapalı yol yanlış adla bildiriliyordu (çözüldü)
Geliştirme tohumu `kapali_7`: yeni rota kamyonun önünden başlayınca ilk kavşak arkada kalıyor, bütün kavşak yerleri rotanın tek noktasına yığılıyordu. İlk kavşağın yeri artık 0 sayılıyor (`sim/surucu.py`, `_rota_kur`); testi var.

## 3. Kahramanmaraş OpenDRIVE haritasında sürüş (ÇÖZÜLMEDİ)
- **Görülen:** Engelsiz 3 yolculuğun 1'inde vardı. Kamyon boş yolda takılıyor; bir kez boş yolu kapalı bildirdi, bir kez haritaya ait bir cisme çarptı.
- **Bakılanlar:** (1) 60 rastgele yol noktasında duran lidar hiç sahte engel görmedi. (2) 3000 noktada yukarıdan ışın: 24 yerde yol yüzeyinde yaklaşık 0,2 m basamak var. (3) OSM çizgisinin %0,9'u CARLA'dan okunan yol alanının dışında kalıyor.
- **Olası neden (sınanmadı):** kavşaklarda yol alanındaki boşluklar ve yüzeydeki basamaklar.
- **Sonraki adım:** kavşak yüzeylerini birleştirmek ya da OSM'i sadeleştirip (çok yakın kavşakları birleştirip) yeniden çevirmek.
