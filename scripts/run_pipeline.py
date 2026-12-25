"""Goruntu + A/B -> rota resmi.

Varsayilan (K-18): temiz_seed1 + Microsoft bina haritasi (3 m pay). Cok emin bina (olasilik >= T) yolu S7 kuraliyla
kapatir (K-19; --kural 25m eski kural), 0,5 ile T arasindaki bina yolu belirsiz yapar (+50 m). Uc kullanim:
  --isaret maras              hazir data/model_isaret/maras.geojson okunur; model kurulumu gerekmez
  --harita ms.geojson         model calisir, isaretler data/model_isaret/<goruntu adi>.geojson'a yazilir
                              (dosya varsa durur; bilerek degistirmek icin --uzerine-yaz)
  --model eski                K-18'den onceki model (post_best; --pre ile 6 kanalli best_model), yalniz acikca istenince
"""
import argparse
from pathlib import Path
import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer
from rasterio.transform import from_bounds
from rasterio.warp import transform_bounds
from dr import model_isaret
from dr.belirsiz import rota_riski
from dr.georef import detections, classify
from dr.routing import load_graph, close_edges_near, delay_edges_near, shortest_route, clearing_route
from dr.senaryo import engeller


def load_input(image_path, bbox=None):
    # GeoTIFF: koordinat dosyadan. PNG/JPG: koordinat --bbox'tan (bati, guney, dogu, kuzey).
    if str(image_path).lower().endswith((".tif", ".tiff")):
        with rasterio.open(image_path) as src:
            img = np.moveaxis(src.read([1, 2, 3]), 0, -1)
            T, crs = src.transform, src.crs
            ll = transform_bounds(crs, "EPSG:4326", *src.bounds)
        return img, T, crs, ll
    if bbox is None:
        raise ValueError("PNG/JPG icin --bbox zorunlu")
    img = np.array(Image.open(image_path).convert("RGB"))
    H, W = img.shape[:2]
    return img, from_bounds(*bbox, W, H), "EPSG:4326", tuple(bbox)


def model_isaretleri(image_path, img_shape, T, src_crs, crs, harita=None, kayma=(0.0, 0.0), isaret=None, uzerine_yaz=False):
    """K-18: isaret dosyasi (hazir ya da simdi uretilen) -> (dr.model_isaret.oku ciktisi, cizim icin olasilik resmi)."""
    from rasterio.features import rasterize
    if isaret is None:
        if harita is None:
            raise SystemExit("HATA: varsayilan model Microsoft bina haritasi olmadan kullanilamaz (K-18). --harita <ms.geojson> "
                             "ya da hazir isaret icin --isaret <saha> verin. Eski model icin: --model eski")
        isaret = Path(image_path).stem
        try:  # model calismadan once: maras.tif, hazir maras.geojson'u silmesin
            model_isaret.yazilabilir_mi(model_isaret.dosya(isaret), uzerine_yaz)
        except FileExistsError as e:
            raise SystemExit("HATA: {} Hazir dosyayi kullanmak icin: --isaret {}".format(e, isaret))
        try:
            import segmentation_models_pytorch  # noqa: F401
        except ImportError:
            raise SystemExit("HATA: modeli calistirmak icin segmentation_models_pytorch gerekir (README, 'Model'). "
                             "Hazir isaret dosyasi icin --isaret <saha> yeterlidir.")
        from scripts.model_isaret import goruntu
        goruntu(image_path, harita, isaret, kayma, uzerine_yaz)
    yol = model_isaret.dosya(isaret)
    if not yol.exists():
        raise SystemExit("HATA: isaret dosyasi yok: {}".format(yol))
    g = model_isaret.oku(yol, src_crs)
    sekil = [(p, 0.55) for p in g["belirsiz"]] + [(p, 1.0) for p in g["kapat"]]  # yalniz cizim: iki renk
    prob = rasterize(sekil, out_shape=img_shape, transform=T, dtype="float32") if sekil else np.zeros(img_shape, "float32")
    return model_isaret.oku(yol, crs), prob


def eski_model(G, img, T, src_crs, crs, R, thr, min_area, pre_path=None):
    """K-18'den onceki yol: post_best (3 kanal) ya da --pre ile best_model (6 kanal), bina suzgeci yok."""
    from dr.infer import load_model, predict_prob
    model_in = img
    if pre_path is not None:
        with rasterio.open(pre_path) as pr:
            assert pr.crs == src_crs and pr.transform == T and (pr.height, pr.width) == img.shape[:2], \
                "Oncesi ve sonrasi goruntu ayni piksel izgarasinda degil"
            pre = np.moveaxis(pr.read([1, 2, 3]), 0, -1)
        model_in = np.concatenate([pre, img], axis=2)  # egitimdeki sira: [pre, post]
    model = load_model("checkpoints/best_model.pth", 6) if pre_path else load_model("checkpoints/post_best.pth")
    prob = predict_prob(model, model_in)
    dets = detections(prob, T, src_crs, crs, thr=thr, min_area_m2=min_area)
    strong, weak = classify(dets)
    n = close_edges_near(G, strong, R=R)
    m = delay_edges_near(G, weak, R=R)
    print("Tespit: {} (guclu {}, zayif {}) | kapanan: {} | gecikmeli: {} / {} kenar".format(
        len(dets), len(strong), len(weak), n, m, len(G.edges)))
    return prob, n, m


def run(image_path, bbox, a, b, R=25.0, thr=0.5, min_area=10.0, pre_path=None, model="temiz", harita=None,
        kayma=(0.0, 0.0), isaret=None, kural=model_isaret.KURALLAR[0], uzerine_yaz=False):
    if model not in ("temiz", "eski"):
        raise ValueError("model 'temiz' ya da 'eski' olmali")
    if model == "temiz" and pre_path is not None:
        raise SystemExit("HATA: --pre yalniz eski modelle calisir: --model eski ekleyin")
    img, T, src_crs, ll = load_input(image_path, bbox)
    H, W = img.shape[:2]
    G = load_graph(*ll)
    crs = G.graph["crs"]
    f = Transformer.from_crs(src_crs, crs, always_xy=True).transform
    (x0, y0), (x1, y1) = f(*(T * (0, H))), f(*(T * (W, 0)))
    gx, gy = (x1 - x0) / W, (y1 - y0) / H
    print("Goruntu: {}x{} | GSD: {:.2f} x {:.2f} m/piksel".format(W, H, gx, gy))
    if abs(gx - gy) / ((gx + gy) / 2) > 0.05:
        print("UYARI: piksel kare degil ({:.2f} x {:.2f} m): kose koordinatlari ile goruntu en-boy orani uyusmuyor olabilir".format(gx, gy))
    _, L0 = shortest_route(G, a, b)
    if model == "eski":
        prob, n, m = eski_model(G, img, T, src_crs, crs, R, thr, min_area, pre_path)
    else:
        g, prob = model_isaretleri(image_path, (H, W), T, src_crs, crs, harita, kayma, isaret, uzerine_yaz)
        n, m = model_isaret.uygula(G, g, R=R, kural=kural)
        print("Isaretli bina: {} cok emin, {} emin degil | kapanan: {} | belirsiz: {} / {} kenar".format(
            len(g["kapat"]), len(g["belirsiz"]), n, m, len(G.edges)))
        print("Yol kapatma kurali: {}".format(kural))
        print("UYARI: model isareti kesin degildir.")
    if L0 is None:
        print("UYARI: hasar uygulanmadan once bile A-B arasi rota yok (yol agi baglantisi).")
    path, L = shortest_route(G, a, b)
    temizle = []
    if path is None:
        path, temizle = clearing_route(G, a, b)
        uz = sum(min(d["length"] for d in G[u][v].values()) for u, v in temizle)
        print("ACIK ROTA YOK. En az temizleme gerektiren rota: {} kapali segment acilmali ({:.0f} m)".format(
            len(temizle), uz))
        for e in engeller(G, temizle):
            print("  Engel {no}: {neden_metni}, {uzunluk_m:.0f} m".format(**e))
    else:
        Lr = sum(min(d["length"] for d in G[u][v].values() if not d.get("closed", False))
                 for u, v in zip(path[:-1], path[1:]))
        print("Rota: {:.1f} m gercek uzunluk | maliyet {:.1f} | hasarsiz: {:.1f} m | uzama: +{:.1f} m".format(
            Lr, L, L0, Lr - L0))
    bel = rota_riski(G, path)["belirsiz_m"]
    if bel:
        print("DIKKAT: {:.0f} m belirsiz yoldan geciyor, yol kapali olabilir; bu rota acik sayilmaz.".format(bel))
    return img, prob, G, path, T, src_crs, temizle


def draw(img, prob, G, path, T, src_crs, out_path, thr=0.5, temizle=()):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    H, W = img.shape[:2]
    back = Transformer.from_crs(G.graph["crs"], src_crs, always_xy=True).transform
    inv = ~T  # affine'in tersi: kaynak CRS -> piksel

    def px(x, y):
        return inv * back(x, y)

    fig, ax = plt.subplots(figsize=(10, 10 * H / W))
    ax.imshow(img)
    ax.imshow(np.ma.masked_where(prob <= thr, prob), cmap="autumn", alpha=0.5)
    for u, v, d in G.edges(data=True):
        if "geometry" in d:
            coords = list(d["geometry"].coords)
        else:
            coords = [(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])]
        xs, ys = zip(*[px(x, y) for x, y in coords])
        if d.get("closed", False):
            renk, kal = "red", 1.8
        elif d.get("delay", 0) > 0:
            renk, kal = "orange", 1.4
        else:
            renk, kal = "white", 0.6
        ax.plot(xs, ys, color=renk, lw=kal, alpha=0.8)
    if path:
        xs, ys = zip(*[px(G.nodes[n]["x"], G.nodes[n]["y"]) for n in path])
        ax.plot(xs, ys, color="cyan", lw=3)
    for u, v in temizle:
        xs, ys = zip(*[px(G.nodes[n]["x"], G.nodes[n]["y"]) for n in (u, v)])
        ax.plot(xs, ys, color="magenta", lw=6)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.savefig(out_path, dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--image", required=True)
    p.add_argument("--bbox", nargs=4, type=float, default=None, metavar=("BATI", "GUNEY", "DOGU", "KUZEY"),
                   help="Sadece PNG/JPG icin. GeoTIFF koordinati kendi icinde tasir.")
    p.add_argument("--a", nargs=2, type=float, required=True, metavar=("ENLEM", "BOYLAM"))
    p.add_argument("--b", nargs=2, type=float, required=True, metavar=("ENLEM", "BOYLAM"))
    p.add_argument("--model", choices=["temiz", "eski"], default="temiz", help="temiz: K-18 varsayilani; eski: post_best")
    p.add_argument("--harita", default=None, help="Microsoft bina haritasi (GeoJSON); temiz modeli calistirmak icin zorunlu")
    p.add_argument("--isaret", default=None, help="Hazir data/model_isaret/<ad>.geojson; model calismaz")
    p.add_argument("--uzerine-yaz", action="store_true",
                   help="--harita ile: ayni adli isaret dosyasi varsa degistir (yoksa hata verir)")
    p.add_argument("--kayma", nargs=2, type=float, default=(0.0, 0.0), metavar=("GUNEYE_M", "DOGUYA_M"),
                   help="Haritayi goruntuye oturtan kayma (scripts.kayma_olc)")
    p.add_argument("--kural", choices=model_isaret.KURALLAR, default=model_isaret.KURALLAR[0],
                   help="Model binalarinin yolu nasil kapattigi: S7 (varsayilan, K-19) ya da 25m")
    p.add_argument("--R", type=float, default=25.0, help="25m kuralinin, belirsiz isaretlerin ve eski modelin mesafesi")
    p.add_argument("--thr", type=float, default=0.5, help="Yalniz eski model")
    p.add_argument("--min-area", type=float, default=10.0, help="Yalniz eski model")
    p.add_argument("--pre", default=None, help="Deprem oncesi GeoTIFF: 6 kanalli eski model (--model eski gerekir)")
    p.add_argument("--out", default="outputs/rota.png")
    args = p.parse_args()
    img, prob, G, path, T, src_crs, temizle = run(args.image, args.bbox, tuple(args.a), tuple(args.b),
                                         args.R, args.thr, args.min_area, args.pre,
                                         args.model, args.harita, args.kayma, args.isaret, args.kural, args.uzerine_yaz)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    draw(img, prob, G, path, T, src_crs, args.out, args.thr, temizle)
    print("Gorsel:", args.out)
