# Kaynaklar

| Kaynak | Ne için | Lisans | Nasıl kullanıldı |
|---|---|---|---|
| CARLA 0.9.16 (carla.org) | 3 boyutlu simülatör | Kod MIT, görseller CC-BY | Hazır paket, değiştirilmedi |
| OpenStreetMap (Overpass) | Yol haritaları | ODbL, "© OpenStreetMap katkıcıları" | Türkoğlu ve Kahramanmaraş yolları |
| OpenStreetMap, 2023-04-01 tarihli bina izleri (Overpass) | Aşama 12'nin dünyaları, Maraş sahnesindeki binalar | ODbL, "© OpenStreetMap katkıcıları" | Kutuda 2470 bina; çoğu depremden sonra eski görüntülerden çizilmiş |
| Maxar Open Data, 11 Şubat 2023 uydu fotoğrafı | Maraş sahnesinin zemini, tanıtım videosu | CC BY-NC 4.0 (ticari kullanılamaz) | `veri/osm/`, git'e girmez |
| Canadian Traveller Problem (Papadimitriou ve Yannakakis, 1991) | Kapalı çıkabilecek yollarla rota düşüncesi | – | Yalnız problem tanımı; yöntem ve kod bizim |
| disaster-routing (bizim proje, `22f29ce`) | Hasar işaretleri, S7 kuralı, kapalı yollar | – | `veri/afet-rota`, yalnız okundu |
| AESK `pure_pursuit_ros2` | Saf takip fikri | Apache-2.0 | Yöntem örnek alındı, kod yeniden yazıldı |
| AESK `aesk_object_localization_ros2`, `aesk_collision_detection_2` | Görülme sayacı, engel izleme fikri | Apache-2.0 | Yöntem örnek alındı, kod yeniden yazıldı |
| AESK `aesk_planner_stateful_mediator` | Durum makinesi fikri | MIT | Fikir; "açık yol yoksa eski yola devam" davranışı BİLEREK alınmadı |
| AESK `aesk_global_controller_ROS2` | – | Lisans yazmıyor | Kod alınmadı |

Hiçbir kulüp dosyası doğrudan kopyalanmadı ya da satır satır uyarlanmadı.

## Beşinci tur
`yaya_sinavi/` klasörü Kuzey'indir (`github.com/Meyusun/disaster-routing`, dal `yaya-sinavi`, `7ca708e`); aynen kopyalandı, değiştirilmedi. Düzeltmelerin nedenleri onun `yaya_sinavi/RAPOR.md` dosyasından; kod bizim. `ortak/yaya_ek.py` ve `sim_carla/yaya.py` onun koşucusunu dışarıdan çağırır.

## Dördüncü tur
`beyin/manevra.py` `_dar` (3,1 m sınırı) ve `beyin/karar.py` 90 sn kuralı: fikir Kuzey'in `kamyon-ortak` dalından (`e5172b6`, `sim/algi.py`, `sim/surucu.py`); kod bizim yapıya göre yazıldı. `tests/test_tur4.py` onun `tests/test_sim_ortak.py` dosyasındaki durumlardan uyarlandı.

## Üçüncü tur: Kuzey'in kodundan alınanlar
`github.com/Meyusun/disaster-routing`, dal `otonom-kamyon`, `041598a`. Her dosyanın başında kaynağı yazar.

| Bizim dosya | Onun dosyası |
|---|---|
| `beyin/manevra.py` | `sim/planla.py` (`hibrit`, `manevra`, `_uzaklik_alani`, `_geri_topla`, `uygunluk`) |
| `beyin/zemin.py` | `sim/algi.py` (`zemin_ayir`) |
| `beyin/surus.py` `_uzamsal` (kapalı) | `sim/kontrol.py` (`uzamsal`) |
| `ortak/harita_kur.py` düğüm yeri | `sim/carla_kosu.py` (`harita_oku`) |
| `ortak/cekirdek.py` | lidar ve hareketliler doğrudan `sim/lidar.py`, `sim/dunya.py` dosyalarından çağrılır |
