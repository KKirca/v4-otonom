# Ortak düzenin ölçütleri

**Ölçümden önce yazıldı ve gönderildi; sonuca göre değişmez.** Eski ölçütler (`OLCUTLER.md`) ve eski sonuçlar aynen durur.

## Koşullar
Kamyon 8 × 2,5 m, dingil arası 4,5 m, en çok 35° direksiyon, 0,2 s saf gecikme. Hız 25 km/sa, engel yanında 10 km/sa. Lidar 360°, 40 m, 0,5°, 3 cm. Geçmek için 2,5 + 2 × 0,3 = **3,1 m** gerekir. Son çare KAPALI. Haritalar: 4 × 4 ızgara (çift tohum), Türkoğlu 700 m kare (tek tohum). Bina, trafik ve yaya yok.

## Bir koşu ne zaman geçer
Hepsi birden:
1. Kamyonun gerçek dikdörtgeni hiçbir engele değmez.
2. Hiçbir teker yolun dışına 0,5 m'den çok çıkmaz.
3. B kavşağının 9 m yakınında, süre sınırı (600 s) dolmadan durur.
4. 3,1 m'den dar geçide girmez: gövde, geçidin en dar yerindeki çizgiye değerse başarısızdır, çarpmasa da.
5. Geçilebilir yolu "kapalı" diye bildirmez; kapalı yolu bildirir.

Engel yanındaki hız (1 m içinde) CSV'ye yazılır; ayrı bir geçme şartı değildir.

## Sınav (B6): `python -m sim.ortak_kos --sinav 4000`
| Aşama | Koşu | İçerik | Eşik |
|---|---|---|---|
| surus | 10 | engelsiz | ≥ 9 |
| gecme | 10 | 7 geçilebilir (3,4–4,5 m kalıyor: tek, çift, köşe, park, uzun, çok) + 3 geçilemeyecek kadar dar (1,5–2,9 m) | ≥ 8 |
| kapali | 5 | tam kapalı, dar delik (1,5–2,9 m), iki kapalı yol, ilk sokak kapalı, tam kapalı | ≥ 4 |

Senaryolar `sim/senaryolar/<aşama>_<tohum>.json` olarak ölçümden önce gönderilir ve sınav bu dosyalardan bir kez koşulur. Dar geçitte doğru davranış: girmeden "kapalı" demek ve öbür yoldan varmak. Kalırsa hata geliştirme tohumlarında (0–99) düzeltilir, yeni tohumlarla (5000, 6000) yinelenir. En çok 3 sınav; hepsi raporda.

## Kahramanmaraş (B7): merkez 37.5800, 36.9300, kutu yarısı 500 m, süre sınırı 1500 s
Yol ağı (OSM, 5 Şubat 2023), binalar ve yıkık binaların yeri gerçek. **Yola konan ek engeller bizimdir.** Yıkık binanın enkazının yola 1,0–9,4 m yayılması **varsayımdır**. Hasar modeli çalışmaz; hazır işaret dosyası S7 kuralıyla okunur.

**Zincir, `python -m sim.ortak_maras zincir 4100`:** aynı 5 yolculuk iki kez koşulur. Uydu rotasının üstüne yolu kapatan bir engel konur.
- Bildirim ve yeni rota AÇIK: ≥ 4 / 5 geçer (yukarıdaki 5 kural).
- KAPALI (kıyas): kamyon kapalı yolu bulunca bildirimi yalnız kaydeder ve durur. Beklenti 0 varış; çarpma olmamalı.

**Son çare, `python -m sim.ortak_maras soncare 4000`:** aynı 20 çift, ayar KAPALI ve AÇIK. İki sayı yan yana yazılır.
- Her iki hâlde de eşik 20'de en az 17 varış (eski Kahramanmaraş ölçütüyle aynı) ve 0 çarpma.
- KAPALI hâlde varamayan kamyon güvenle durmalı; çarpma ya da süre dolması bundan sayılmaz.

## CARLA (B8)
Town02_Opt, itfaiye aracı 8,46 × 2,9 m; geçme sınırı 2,9 + 2 × 0,3 = **3,5 m**. Öbür koşullar aynı. Kamyon ölçüsü farklı olduğu için sonuç ayrı yazılır.
- Hız: 10 dakika kesintisiz sürüşte ortalama ve en düşük (5 saniyelik pencere) en az 10 kare/sn. 1 saniyelik en düşük de yazılır.
- Sınav `python -m sim.ortak_carla sinav 4000`: eşikler aynı (≥ 9 / 10, ≥ 8 / 10, ≥ 4 / 5). Geçilebilir enkazda 3,8–4,8 m, dar geçitte 1,8–3,3 m kalır. Enkaz, kamyon boyundan alçak dal sarkan yere konmaz (neden: `ENGELLER.md`, 1).
- Kahramanmaraş OpenDRIVE (zaman kalırsa): yol hizası medyanı ≤ 2,0 m, p95 ≤ 2,5 m.
