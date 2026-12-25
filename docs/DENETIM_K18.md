# K-18 kodunun denetimi (2026-12-24)

Kod başkası yazmış gibi okundu. Ayrı kopyalarda 26 küçük bozma denendi (eşiğin `>=` yerine `>` olması, 25 m yerine 35 m, yanlış bina, yanlış model adı gibi).

- **26 bozmanın 14'ünü testler yakaladı, 12'sini yakalamadı.** Kaçanlar: model yarıçapı (2 yer), Kahramanmaraş kutusu, kapalı yolun "gecikmeli" de sayılması, bölge dışı nokta sınırı, `run_pipeline`'da çizim sırası ve `--R`, işaret üretiminde T / bina seçimi / harita kontrolü / model adı, sayfadaki renk. Hepsi için `tests/test_denetim.py` yazıldı; şimdi 26'sı da yakalanıyor.
- **Bulunan iki gerçek hata düzeltildi:**
  1. İki kavşak arasında iki ayrı yol varsa, "en güvenli" rota uzun ama emin yolu seçse bile sayfa kısa ve belirsiz yolu çiziyor, riski ona göre yazıyordu (`dr/belirsiz.py`, `web/app.py`).
  2. Aynı iki kavşak arasında gidiş ve dönüş ayrı yollarsa, biri hasar haritasında çizilmiyordu (`dr/senaryo.py`).
  Üç sahada (AOI17, AOI16, Kahramanmaraş; 2023-02-05 haritası) iki hatanın da etkilediği yol sayısı 0. Eski sonuçlar değişmez.
- **Sayfadaki sayı karışıklığı:** "Kapalı N / M yol" gidiş ve dönüşü ayrı sayıyor, katman listesi tek sayıyor. Yazıya "gidiş ve dönüş ayrı sayılır" eklendi.
- **Düzeltildi (2026-12-25):** `run_pipeline --image maras.tif` gibi bir ad `data/model_isaret/maras.geojson` dosyasının üstüne sessizce yazıyordu. Artık dosya varsa program model çalışmadan durur; değiştirmek için `--uzerine-yaz` gerekir. `scripts.model_isaret maras` ve `goruntu` için de aynı.
- AOI17: 4270 m / R=25 4522 m (değişmedi). `dr/routing.py` değişmedi.
