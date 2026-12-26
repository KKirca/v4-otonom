# Hızlı başlangıç

**Bu proje ne yapar?** Depremden sonra bir yardım aracının A noktasından B noktasına hangi yoldan gidebileceğini bulur. Yıkık binaların, fay kırığının ve zemin sıvılaşmasının etkilediği yolları hesaba katar, sonucu haritada gösterir. 6 Şubat 2023 depreminin dört bölgesi hazırdır.

**Ne yapmaz?** Yolun gerçekten açık olduğunu garanti etmez. Yıkık bina bilgisi uzman haritasından ya da uydu fotoğrafına bakan bir modelden gelir, ikisi de yanılabilir.

## Kurulum (bir kez, Linux)

1. [Miniforge](https://conda-forge.org/download/) kurun.
2. Terminalde:
   ```bash
   git clone -b v4 https://github.com/Meyusun/disaster-routing.git afet-rota
   cd afet-rota
   conda env create -f environment.yml
   ```
3. [Drive klasörünü](https://drive.google.com/drive/folders/1BtGMfiZsfH_kxsMKD06fyXKdKhWfin-c) açın (açılmazsa Kuzey'den paylaşım isteyin). Üç veri parçasını (`v4otonom_veri_onbellek.tar.gz.part00`, `01`, `02`), `maras.geojson` ve `islahiye.geojson` dosyalarını `afet-rota` klasörüne indirin, sonra:
   ```bash
   cat v4otonom_veri_onbellek.tar.gz.part0* | tar xz
   mkdir -p data/model_isaret && mv maras.geojson islahiye.geojson data/model_isaret/
   ```

Model dosyası ve ekran kartı gerekmez.

## Kullanım

1. `bash web/baslat.sh` yazın. Tarayıcı kendiliğinden açılır (açılmazsa: http://127.0.0.1:5000).
2. İlk açılışta yol haritaları internetten iner; birkaç dakika sürebilir. Sonra internet gerekmez.
3. Sağdan bölgeyi seçin, **Örnek A–B** düğmesine basın. Ya da haritada önce A'ya, sonra B'ye tıklayın.

| Haritada | Anlamı |
|---|---|
| Mavi çizgi | En kısa rota |
| Yeşil kesikli çizgi | En güvenli rota (belirsiz yollardan kaçınır) |
| Kırmızı, mor, siyah | Kapalı: yıkık bina, fay kırığı, model işareti |
| Sarı noktalı | Belirsiz, kapalı olabilir |
| Turkuaz kesikli | Bilinmiyor, orada hasara bakılmadı |
| Pembe ve numaralar | Açık rota yok; geçişin üstündeki engeller |

Doğru çalışıyorsa: **AOI17**, bugünkü harita, Örnek A–B → iki rota da **4.522 m**.

Kapatmak için terminalde Ctrl+C.

## Takılırsanız

| Belirti | Çözüm |
|---|---|
| "… katmanı yok" uyarısı | 3. adımdaki dosyalar yerinde değil |
| "Yol haritası alınamadı" | İnternete bağlanın, biraz sonra sayfayı yenileyin |
| "'disaster' ortamı açılamadı" | `conda env create -f environment.yml` komutunu yeniden çalıştırın |

Ayrıntı: `README.md`. Sunum akışı: `docs/DEMO_AKISI.md`. Projenin durumu: `DURUM.md`.
