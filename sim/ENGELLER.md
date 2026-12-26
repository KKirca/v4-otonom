# Engeller
- **PLAN_KUZEY.md yok (2026-12-26).** Ev klasörünün tamamı, Drive (ad ve son değişenler) ve iki deponun git geçmişi arandı. Yedek: mesajdaki talimattan `sim/PLAN.md` yazıldı. "Plandaki pip paketleri" listesi bilinmiyor; yalnız gerekenler kuruldu: carla, numpy, scipy, shapely, matplotlib, networkx, opencv-python-headless, pytest.
- **CARLA ekran kartını kullanmadı.** `CarlaUE4.sh` olduğu gibi başlatılınca kartta 14 MB, işlemcide %210 kullanım vardı. Çözüm: `VK_ICD_FILENAMES` ile NVIDIA Vulkan sürücüsü ve `-prefernvidia` (kartta yaklaşık 5 GB). Sistem ayarı değişmedi.
- **Disk.** Arşiv açılınca 20,3 GB, boş yer 21 GB idi. Hata ayıklama dosyaları (`*.debug`, `*.sym`) ve `HDMaps` açılmadı; sürüş için gerekmiyorlar. Arşiv açıldıktan sonra silindi.
- **`carla` ortamına osmnx de kuruldu**, çünkü `dr.routing` onu içe aktarıyor. "Plandaki pip paketleri" listesi elde olmadığı için bu, gereken en küçük kurulum olarak seçildi.
- **CARLA'nın kamyonu daha geniş.** Uygun kamyon 2,9 m (basit ortamda 2,5 m); bu yüzden CARLA'da enkazın yanındaki boşluk 4,0–4,8 m alındı.
