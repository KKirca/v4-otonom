# Otonom kamyon simülasyonu: plan

> **Bu dosya `PLAN_KUZEY.md` DEĞİLDİR.** 26 Aralık 2026 gecesi `PLAN_KUZEY.md` bilgisayarda (`~/Downloads`, `~/İndirilenler`, bütün ev klasörü), Drive'da ve git geçmişinde bulunamadı. Bu planı Claude, Kuzey'in o geceki mesajındaki sıra, kural ve yasaklardan yazdı. Asıl planla ayrılan yerler olabilir; asıl plan bulunursa karşılaştırılmalı.

Amaç: rota programının bulduğu yolda, depremli bir şehirde kendi kendine giden bir yardım kamyonunun simülasyonu. Kamyon enkazı kendi lidarıyla görür, sığarsa yanından geçer, sığmazsa yolu kapalı diye bildirir ve yeni rota alır.

## Sıra
| Aşama | İş | Bitti sayılır eğer |
|---|---|---|
| 0 | Hazırlık, dal, CARLA 0.9.16 indirme, `carla` ortamı | Arşiv açıldı, sürüm okundu |
| K | README düzeltmesi, tez v4 | README dalı gönderildi, `outputs/tez/tez_metni_v4.md` var |
| 1 | Basit ortam: araç modeli, dünya, lidar | Testler geçiyor |
| 2 | Sürüş (engelsiz) | `OLCUTLER.md` sınavı |
| 3 | Enkazın yanından geçme | `OLCUTLER.md` sınavı |
| 4 | Kapalı yolu bildirme, yeni rota | `OLCUTLER.md` sınavı |
| 5 | CARLA'da aynı sürücü | En az bir uçtan uca koşu, ya da YEDEK |
| 6 | Kahramanmaraş'ın gerçek yol ağı | Sınav |
| 7 | Bütün zincir: işaret → dr rotası → sürüş → bildirim → yeni rota | Uçtan uca koşu ve kayıt |
| 8 | Kontrol, belgeler, rapor | Testler, AOI17, push, özet |

Öncelik 2, 3, 4. CARLA takılırsa basit ortamla devam. Süre sınırı 10 saat (bitiş 26 Aralık 14:28); dolarsa önce Aşama 8.

## Kurallar
- Sürüş kodu bizim. Genel kütüphane (numpy, scipy, shapely, networkx, OpenCV, matplotlib) serbest; hazır sürüş kodu (CARLA `agents`, Traffic Manager, Autoware, Nav2, GitHub projeleri) yok.
- Her ana parçada en az iki seçenek karşılaştırılır (`TASARIM.md`).
- Ölçüt ve senaryo listesi (`OLCUTLER.md`) önce gönderilir, sonra ölçülür; sonuca göre değişmez.
- Kamyon engeli yalnız kendi lidarıyla görür. Semantik lidar yok.
- Çalıştırılmayan şeye "çalışıyor" yazılmaz.
- Takılınca en çok 3 yol, sonra yedek ve `ENGELLER.md`.

## Yasaklar
main, v4, v4-otonom'a push; zorla push; birleştirme; PR. `dr/`, `web/`, `KARARLAR.md`, `HEDEFLER.md` değişmez. Hasar modeli çalışmaz. CARLA dosyası, video, resim, veri, model, tez, log commit edilmez. Var olan dosya silinmez, taşınmaz. `disaster` ve `temiz` ortamları, `~/disaster_routing_V3` değişmez. sudo yok.

## Bitiş şartı
a) `DURUM_SIM.md`'de K ve 0–8 TAMAM / YEDEK / ATLANDI ve kanıtı (1, 2, 3, 4, 8 atlanamaz). b) Testler geçiyor, AOI17 4270 / 4522 m. c) Sınav tablosu. d) `docs/ACIKLAMA_KAMYON.md`, `sim/TASARIM.md`, `sim/README.md`; dal gönderildi; CARLA kapalı. e) En çok 15 satırlık özet.
