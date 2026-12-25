"""Islahiye calisma sahasi: BRIGHT karolarinin yol agi, yikik binalari, kapsama alani ve deprem sonrasi goruntu.

Yol kapatma kurallarinin incelendigi TEK saha (docs/YOL_KAPATMA.md). Model calistirmaz.
Koordinat: EPSG:32637 (metre), HARITA konumu. Goruntu haritaya gore 1-4 m kaymistir (docs/son_olcum_kayma.json):
BRIGHT poligonlari haritaya tasinir, goruntuye cizilen yol ise ters yonde goruntuye tasinir.
"""
import numpy as np

TARIH, CRS = "2023-02-05", "EPSG:32637"
# 1 km x 1 km: BRIGHT'a gore en cok yikik bina iceren kare (100 m adimla arandi); Kahramanmaras sahasiyla ayni boy
MERKEZ = (289044.9, 4099651.3, 290044.9, 4100651.3)


def satirlar():
    from scripts import son_olcum as S
    return S.bright_satirlari("Islahiye"), S.kaymalar()["islahiye"]


def karo_dosyasi(r):
    from scripts.temiz_olc import DIS
    return DIS / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])


def genis_kutu():
    """Butun karolarin kutusu, (bati, guney, dogu, kuzey) derece."""
    R = satirlar()[0]
    return tuple(f(float(r[k]) for r in R) for f, k in ((min, "west"), (min, "south"), (max, "east"), (max, "north")))


def kutu_derece(kutu, pay=0.0):
    """UTM kutusu (+ pay metre) -> (bati, guney, dogu, kuzey) derece."""
    from pyproj import Transformer
    x0, y0, x1, y1 = kutu
    return Transformer.from_crs(CRS, "EPSG:4326", always_xy=True).transform_bounds(x0 - pay, y0 - pay, x1 + pay, y1 + pay)


def bright(sinif=3, en_az_m2=5.0):
    """-> (poligonlar, kapsama). sinif: BRIGHT sinifi (3 yikik). Harita konumunda; karo sinirinda bolunen bina birlesir."""
    import rasterio
    from rasterio.features import shapes
    from shapely.affinity import translate
    from shapely.geometry import box, shape
    from shapely.ops import unary_union
    P, K = [], []
    R, kay = satirlar()
    for r in R:
        dy, dx = kay[r["catalog_id"]][:2]
        with rasterio.open(karo_dosyasi(r)) as s:
            m = (s.read(1) == sinif).astype(np.uint8)
            K.append(translate(box(*s.bounds), xoff=-dx, yoff=dy))
            P += [translate(shape(g), xoff=-dx, yoff=dy) for g, _ in shapes(m, mask=m > 0, transform=s.transform)]
    u = unary_union(P)
    return [g for g in getattr(u, "geoms", [u]) if g.area >= en_az_m2], unary_union(K)


def binalar():
    """Microsoft binalari (harita konumu, EPSG:32637)."""
    from scripts import son_olcum as S
    return list(S.harita("islahiye").geometry)


def isaretler():
    """K-18 modelinin isaretleri: {"kapat": [...], "belirsiz": [...]}."""
    from dr import model_isaret as M
    return M.oku(M.dosya("islahiye"), CRS)


def yol_cizgi(G, u, v, d):
    from shapely.geometry import LineString
    return d.get("geometry") or LineString([(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])])


def goruntu_kesit(merkez, yari_m, boy_px):
    """Harita konumundaki `merkez` (x, y) cevresinde 2*yari_m genis kesit. -> (rgb, donusum) ya da (None, None).
    donusum(x, y): harita konumu -> kesit pikseli (goruntu kaymasi uygulanmis). Kesiti en iyi kaplayan sahne secilir;
    ayni sahnenin bitisik karolari birlestirilir."""
    import cv2
    import rasterio
    from scripts.temiz_olc import DIS
    from dr import teshis as T
    R, kay = satirlar()
    en_iyi = (0.0, None, None)
    for sahne in sorted({r["catalog_id"] for r in R}):
        dy, dx = kay[sahne][:2]
        gx0, gy1 = merkez[0] + dx - yari_m, merkez[1] - dy + yari_m  # goruntu konumu, sol ust
        px = 2 * yari_m / boy_px
        out, dolu = np.zeros((boy_px, boy_px, 3), np.uint8), np.zeros((boy_px, boy_px), bool)
        for r in R:
            if r["catalog_id"] != sahne:
                continue
            with rasterio.open(karo_dosyasi(r)) as s:
                b, tr = s.bounds, s.transform
            if b.left > gx0 + 2 * yari_m or b.right < gx0 or b.top < gy1 - 2 * yari_m or b.bottom > gy1:
                continue
            post = T.karo_yukle(r, DIS)[0]
            A = np.array([[px / tr.a, 0, (gx0 - tr.c) / tr.a + 0.5 * (px / tr.a - 1)],
                          [0, px / -tr.e, (tr.f - gy1) / -tr.e + 0.5 * (px / -tr.e - 1)]])
            k = cv2.warpAffine(post, A, (boy_px, boy_px), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
            m = cv2.warpAffine((post.max(-1) > 0).astype(np.uint8), A, (boy_px, boy_px),
                               flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP) > 0
            m &= ~dolu
            out[m], dolu = k[m], dolu | m
        if dolu.mean() > en_iyi[0]:
            en_iyi = (dolu.mean(), out, _donusum(dx, dy, gx0, gy1, px))
    return (en_iyi[1], en_iyi[2]) if en_iyi[0] >= 0.50 else (None, None)


def _donusum(dx, dy, gx0, gy1, px):
    return lambda x, y: ((np.asarray(x) + dx - gx0) / px, (gy1 - (np.asarray(y) - dy)) / px)
