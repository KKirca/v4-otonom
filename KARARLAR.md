# KARARLAR

Biçim: `K-<numara> | Tarih | Ne değişti | Neden (kanıt) | Neyi etkiliyor`

K-1 | 2026-11-27 | V3'ten V4'e temiz başlangıç. Hedefler artık HEDEFLER.md'deki Adım 0–8. | Proje yapım sırasında sık değişti ve ekibin kafası karıştı. V3 saha deneyinde model enkazsız 2022 görüntüsünde 84, enkazlı 11 Şubat görüntüsünde 69 tespit verdi (docs/arsiv_v3/DURUM.md). | Tüm proje

K-2 | 2026-11-27 | Yol yüzeyi hasar modeli, radar (SAR), drone ve çok araçlı rota "Şimdilik dışarıda". | İndirilebilir bir uydu yol hasarı veri seti bulunamadı. Erişilebilen Türkiye SAR veri setinde tek bir radar çekimi var. | HEDEFLER.md "Şimdilik dışarıda"

K-3 | 2026-11-27 | Kod Claude Code'da yazılır. Plan, karar ve araştırma Claude proje sohbetinde yapılır. | Proje talimatları, bölüm 5 | Çalışma şekli

K-4 | 2026-12-15 | Overpass istekleri `dr/overpass.py` üzerinden: sunucu listesi (overpass-api.de, maps.mail.ru, kumi, private.coffee), sunucu başına 3 deneme, 5·2^i sn bekleme; önce OSMnx'in eski önbelleği. | overpass-api.de bu IP'yi kalıcı engelledi ve engeli HTTP 200 ile bildiriyor; OSMnx 504'te sınırsız bekliyor. | `load_graph`, tüm canlı harita indirmeleri

K-5 | 2026-12-15 | Deprem günü haritası = OSM veritabanının 2023-02-05T00:00:00Z hâli (Overpass attic). Varsayılan hâlâ bugünkü harita (eski sonuçlar korunur). | AOI17'de yol sayısı 228 (2023-02-05) → 583 (bugün); depremden sonra eklenen yollar o gün bilinmiyordu. | `load_graph(tarih=)`, `run_emsr --tarih`

K-6 | 2026-12-15 | Fay kırığı: kırığa R=20 m yakın kenar kapanır (`fay_kapat`). | Çizim ölçeği 1:1.500 (birkaç m), yol yarı genişliği ~5 m, deformasyon kuşağı; R=1/20/50 duyarlılığı raporlandı. R=0 çizgide kullanılamaz (buffer(0) boş). | `dr/katmanlar.py`, `scripts/run_fay.py`

K-7 | 2026-12-15 | Sıvılaşma: eşik 0,10 (K-22 korundu), gecikme = 1,0 × kenar uzunluğu (yarı hız), kenar değeri = kenar boyunca en büyük piksel değeri. Kapatma yok. | AOI17'de 0,05 kenarların %28,2'sini işaretliyor (K-22'deki %34,9 bulgusuyla aynı mertebe). | `dr/katmanlar.py`, `scripts/run_sivilasma.py`

K-8 | 2026-12-15 | "Belirsiz": model olasılığı [0,2; 0,5) veya EMSR "Possibly damaged". Maliyeti değiştirmez; en güvenli rota belirsiz kenara κ=3 × uzunluk ek ceza ile, grafın kopyasında, değişmeyen A* ile bulunur. | KATE-CD test kalibrasyonu: bu banttaki piksellerin %27,6'sı gerçekten hasarlı. | `dr/belirsiz.py`, web arayüzü

K-9 | 2026-12-15 | Varsayılan hasar modeli eski `checkpoints/post_best.pth` olarak kalır; EBD + zor negatifle eğitilen `ebd_post_seed*.pth` kullanılmaz. | Yeni modeller KATE-CD test Dice 0,24–0,38 (eski 0,4898) aldı ve Maxar görüntülerinde hiç tespit vermedi (en büyük olasılık 0,000). Negatif kontrol ölçütünü hiçbir model geçmedi. | `dr/infer.load_model`, Adım 6

K-10 | 2026-12-23 | Hasar modeli yeniden eğitilecek. Yeni veri: BRIGHT Türkiye etiketleri + aynı yerlerin Maxar deprem sonrası görüntüleri. Dice kaybı karo karo değil, bütün grup (batch) üzerinden hesaplanacak. Model, kayba göre değil doğrulama Dice'ına göre seçilecek. Kahramanmaraş'ın tamamı eğitimin dışında. | Eski eğitimde Maxar yalnız enkazsız örnek olarak vardı ve üç model de Maxar'da hiç tespit vermedi (K-9). Eski formül, 8 karodan 1'inde enkaz varken "hiçbir şey bulma" cevabına 0,231, iyi bir modele 0,898 ceza veriyor. | scripts/train_bright.py, Adım 6

K-11 | 2026-12-23 | Adım 3'ün "bitti" şartı değişti: EMSR648 verisi elle indirilen ZIP'lerden "python -m scripts.fetch_emsr EMSR648 --yerel <ZIP'ler> --hedef data/emsr648_indirilen" ile açılır ve run_emsr AOI17 aynı sonucu verir (hasarsız 4270 m, R=25 için 4522 m). | EMSR648 herkese açık listede yok; API HTTP 403 "Authentication credentials were not provided" veriyor (docs/ACIKLAMA_ADIM_3.md). | HEDEFLER.md Adım 3

K-12 | 2026-12-23 | Hasar modeli tek görüntülü (yalnız deprem sonrası), ImageNet ön eğitimli ResNet-34 gövdeli U-Net, 3 tohum. Eğitim verisi xBD + BRIGHT; KATE-CD ve EBD kullanılmaz. Tespitler Microsoft bina haritasıyla süzülür; sonuç süzgeçli ve süzgeçsiz, recall ile birlikte verilir. (Yusuf ve Kuzey onayladı.) | KATE-CD'de 135 Kahramanmaraş karosu, EBD'de 162 İslahiye karosu var (docs/GECE_RAPORU_2026-12-23.md, docs/SIZINTI_ISLAHIYE.md). Yanlış alarmların %94–98'i bina dışında (docs/ADIM6_TESHIS.md); Microsoft haritasıyla süzme, önceden yazılmış ölçütü 0,308 ile geçti (docs/ADIM6_BINA_MASKESI.md, eşik 0,25). | scripts/train_temiz.py, Adım 6

K-13 | 2026-12-23 | post_best ve ondan türeyen modellerin (bright_post_*) Kahramanmaraş sonuçları bağımsız test diye sunulmaz. (Yusuf ve Kuzey onayladı.) | KATE-CD eğitim bölümünde 113 Kahramanmaraş karosu var; 17'si 1 km'lik test sahasının üstünde (docs/GECE_RAPORU_2026-12-23.md, Bölüm 1). | Rapor, tez, sunum

K-14 | 2026-12-23 | Enkazsız kontroller: Kahramanmaraş 2022-07-26 ve Adıyaman 2023-01-18. Ek kontrol: KATE-CD'nin deprem öncesi Kahramanmaraş mozaiği (tarihi bilinmiyor). Mozaikle karşılaştırma yalnız ortak alanda ve aynı piksel boyunda yapılır. Adıyaman eğitime girmez. Bu görüntülerde yalnız son model ölçülür. (Yusuf ve Kuzey onayladı.) | HEDEFLER.md Adım 6 iki enkazsız görüntü istiyor; Adıyaman 2023-01-18 bulutsuz ve KATE-CD ile çakışmıyor (docs/GECE_RAPORU_2026-12-23.md, Bölüm 3). Mozaiğin 2022-07-26 ile benzerliği 0,33, yani ayrı çekim (Yusuf'un scripts/once_mozaik.py ölçümü). | Adım 6 son ölçümü, scripts/negatif_kontrol.py

K-15 | 2026-12-23 | Yol uzunluğu tek sayımla verilir: çift yönlü yol bir kez sayılır. (Yusuf ve Kuzey onayladı.) | Eski toplamlar çift yönlü yolu iki kez sayıyordu; AOI17 200,06 km değil 105,57 km (docs/GECE_RAPORU_2026-12-23.md, Bölüm 6, Adım 2). | scripts/graf_karsilastir.py, scripts/run_sivilasma.py, tez

K-17 | 2026-12-24 | Adım 6 son ölçümünün kuralı: eşik 0,5, Microsoft haritası, 3 m pay; sayı (N) = ortalama olasılığı > 0,5 olan Microsoft binası. Tohum geçer: (a) Kahramanmaraş N(2022-07-26) ≤ 0,5 × N(2023-02-11) ve N(2023-02-11) ≥ 10; (b) Adıyaman 2023-01-18'de tamamı görünen binaların en çok %2'si işaretli. Adım 6, 3 tohum da geçerse biter. Adıyaman 2023-02-08, KATE önce mozaiği, 28 Şubat ve Kahramanmaraş BRIGHT yalnız raporlanır. Ölçüm bir kez yapılır. (Yusuf ve Kuzey onayladı.) | Adıyaman maddesi taslaktan farklı; değişiklik ölçümden ÖNCE yapıldı. Adıyaman 8 Şubat görüntüsü 43° eğik, bulanık ve 17 m kaymış; sonucu iki yönde de bozabilir. %2, İslahiye provasındaki %0,3–0,5'in yaklaşık 4 katı (logs/son_olcum_prova.md). | scripts/son_olcum.py, Adım 6
