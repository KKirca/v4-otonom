# Ölçütler (ölçümden önce yazıldı ve gönderildi; sonuca göre değişmez)

Tarih: 2026-12-26. Sınav komutu: `LC_ALL=C python -m sim.sinav --sinav` (bir kez). Geliştirme tohumları 0–999, **sınav tohumları 1000 ve üstü**; sınav tohumları bu dosya gönderilene kadar hiç çalıştırılmadı.

## Sabitler
- Kamyon 8,0 × 2,5 m, dingil arası 4,5 m, en çok 40° direksiyon. Hız sınırı 30 km/sa. Uydu konumu gürültüsü 0,3 m (σ), lidar menzil gürültüsü 2 cm, %3 kayıp nokta.
- Her senaryo ayrı, rastgele bir şehirdir: 4 × 4 bozuk ızgara, yol genişliği 6,4–7,5 m, yol kenarında binalar, yaklaşık 400–470 m rota.

## Senaryolar
| Aile | Aşama | Sayı (tohum) | İçerik |
|---|---|---|---|
| surus | 2 | 30 (1000–1029) | Engelsiz şehir sürüşü |
| enkaz | 3 | 70 (1000–1069), 7 türden 10'ar | tek: bir yandan enkaz, karşıda 3,5–4,5 m boşluk; cift: 18–26 m arayla karşılıklı iki enkaz; kose: köşeden 17–22 m sonra; park: yol boyu park etmiş araçlar; cok: her uzun sokakta bir enkaz; insan: kamyon 16–22 m yaklaşınca yola çıkan yaya; gecici: yolu geçici kapatıp çekilen araç |
| kapali | 4 | 50 (1000–1049), 5 türden 10'ar | tek: sokak tamamen kapalı; dar: 1,2–2,6 m delik kalıyor; iki: yeni rotada ikinci kapalı sokak; ilk: ilk sokak kapalı, geride yol yok; cikmaz: hedefe hiç yol yok |

3,5 m, rota programının S7 kuralındaki geçiş ölçüsüdür (K-19).

## Bir senaryo ne zaman geçer
Hepsi birden:
1. **Çarpışma yok.** Kamyonun gerçek dış çizgisi hiçbir bina, enkaz (yüksekliği ≥ 0,2 m), araç ya da insana değmez. Yaya, duran kamyonun gövdesine yürümez, durup bekler; kamyonun yayaya çarpması her hızda çarpışmadır.
2. **Tekerler yolda.** Hiçbir teker yol alanının dışına 0,30 m'den çok çıkmaz.
3. **Yanlış bildirim yok.** Geçilebilir bir yol "kapalı" diye bildirilmez.
4. **Varış.** Kamyon hedef kavşağın 9 m yakınında durur (süre sınırı 900 s). "cikmaz" türünde varış yerine: açık yol kalmadığını söyleyip güvenle durur.
5. "kapali" ailesinde en az bir gerçek kapalı yol bildirilir.

## Aşama ne zaman geçer
| Aşama | Eşik |
|---|---|
| 2 sürüş | 30 / 30 ve bütün koşularda ortalama çizgi sapması ≤ 0,30 m |
| 3 enkaz | ≥ %95 (en az 67 / 70) |
| 4 kapalı yol | ≥ %90 (en az 45 / 50) |

Geçmezse sonuç olduğu gibi yazılır. Kod düzeltilip yeniden denenirse **yeni** tohumlar (2000 ve üstü) kullanılır ve iki sonuç da yazılır.

## Yalnız rapor (eşik yok)
- Dar geçit eğrisi: boşluk 2,7–3,6 m, her değerde 12 şehir (`python -m sim.sinav --egri`): kaçında yanından geçti, kaçında kapalı deyip başka yoldan vardı.
- Kahramanmaraş (Aşama 6) ve bütün zincir (Aşama 7) için ölçüt aşağıya, o ölçümden önce eklenir.
- CARLA (Aşama 5): aynı.

---

# Ek ölçütler (26 Aralık 2026; aşağıdaki ölçümlerin hepsinden önce yazıldı ve gönderildi)

## Neden ikinci sınav
İlk sınavdan (tohum 1000+, kod `bed9b1b`) sonra sürücü değişti. Değişiklikler Kahramanmaraş ve CARLA **geliştirme** koşularında görülen hatalardan çıktı: hedefteki bina engel sayılıyordu; dönüş sığmazsa daha geriden ya da kavşakta manevrayla deneniyor; engelin dibinde kilitlenme; yer varken "kapalı" demeden önce geri çekilme; dar manevrada direksiyonu bekleme ve gerçek gidişin denetimi; geri çıkışı onarma. İlk sınavın sonucu eski koda aittir ve öyle yazılır.

## İkinci sınav (yeni kod)
`python -m sim.sinav --sinav --ilk 2000`: aynı aileler, aynı sayılar, aynı geçme şartları ve aynı eşikler; tohumlar 2000–2029, 2000–2069, 2000–2049. Bir kez.

## Kahramanmaraş (Aşama 6) ve bütün zincir (Aşama 7)
`python -m sim.maras --sinav`, bir kez. 20 başlangıç-hedef çifti (tohum 1000–1019), iki kip, aynı dünya.
- Yol ağı: OpenStreetMap, 5 Şubat 2023. Bina: Microsoft haritası. Yıkık bina: BRIGHT etiketi; yalnız dünyayı kurar, sürücüye verilmez.
- **Enkazın yola yayılması bilinmiyor, varsayımdır:** her yıkık bina için 1,0–9,4 m arasında rastgele. Sınavda geliştirmeden farklı enkaz (enkaz tohumu 1) kullanılır.
- Çift: saha içinde, 300–900 m arayla; gerçekte 3,5 m'lik geçitlerle gidilebilir bir yol var.
- **bilgisiz (6):** kamyon hasarı bilmez, en kisa yoldan başlar. **zincir (7):** modelin hazır işaretleri → S7 kuralı → en güvenli rota → sürüş → kapalı bildirimi → yeni rota.
- Bir yolun "3,5 m'lik geçidi var" sayılması için geçit, yolun iki ucundaki kavşak noktasının 2 m yakınına kadar sürmeli (geliştirmede 4 m idi; geliştirme çifti M13'te kavşağı enkaz dolu bir yol "açık" sayılıyordu, sınavdan önce düzeltildi).
- Geçme: çarpışma yok; teker yol dışı ≤ 0,30 m; 3,5 m'lik geçidi olan yol kapalı diye bildirilmez; hedefe 9 m içinde varış (süre sınırı 1500 s).
- Eşik: bilgisiz ≥ 17 / 20; zincir ≥ 16 / 20. Modelin işaretleri yüzünden hiç rota çıkmazsa koşu geçmemiş sayılır ve ayrıca yazılır.
- Yalnız rapor: iki kipin süre, yol ve bildirim sayısı farkı.

## CARLA (Aşama 5)
`python -m sim.carla_kosu --sinav`, bir kez. CARLA 0.9.16, Town02_Opt, itfaiye kamyonu (8,46 × 2,9 m), önde ve arkada birer etiketsiz `ray_cast` lidar. Trafik ve yaya yok. Konum: CARLA'nın gerçek konumu + 0,3 m gürültü (uydu benzetimi); hız ve dönme hızı da gürültülüdür.
- 3 tür × 10 senaryo (tohum 1000–1009): surus (engelsiz); enkaz (bir yandan moloz, 4,0–4,8 m boşluk); kapali (yol tamamen kapalı, başka yol var).
- Geçme: çarpışma algılayıcısı yol ve kaldırım dışında hiçbir şeye değme yazmaz; teker yol dışı ≤ 0,30 m; hedefe 9,5 m içinde varış (süre sınırı 400 s); geçilebilir yol kapalı diye bildirilmez; kapalı yol bildirilir.
- Eşik: her türde ≥ 8 / 10.

---

# Son kodun ölçümü (26 Aralık 2026; ölçümden önce yazıldı ve gönderildi)

Kahramanmaraş'ın birinci ölçümü eşiğin altında kaldı (11 / 20 ve 12 / 20, `SONUCLAR.md`). Sürücü düzeltildi: geniş yolda ±9 m'ye kadar kaçış; geri çıkış ile kavşakta dönüş tek maliyet sırasında; manevrada önce 0,25 m pay; yol kenarı manevrada da denetlenir; başka yol kalmayınca yalnız **modelin** kapattığı yollar cezayla (500 m) denenir. Düzeltirken birinci ölçümün çiftleri incelendi, bu yüzden bir daha ölçüm için kullanılmaz.

Ölçüt ve eşikler **aynıdır**; yalnız tohumlar yenidir. Her biri bir kez:
- `python -m sim.maras --sinav --ilk 2000`: çift 2000–2019, enkaz tohumu 2.
- `python -m sim.sinav --sinav --ilk 3000`: tohum 3000–3029, 3000–3069, 3000–3049.
- `python -m sim.carla_kosu --sinav --ilk 2000`: 3 tür × tohum 2000–2009.

Bu ölçümlerden sonra sürücü bir daha değiştirilmez; sonuç neyse odur.
