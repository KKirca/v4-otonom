"""Adim 6: tahmini bina haritasiyla maskeleme (tek goruntulu modelin bina disi yanlis alarmlarini atmak icin).

Fikir: model olasiligi p, bina haritasinin (OSM, Microsoft ya da ust sinir olarak BRIGHT) disinda 0 yapilir.
Bina sinirina 'pay' metre eklenebilir: enkaz bina tabanindan tasar, harita ile goruntu arasinda kayma olur.

Harita poligonlari karonun projeksiyonunda (BRIGHT/Maxar: EPSG:32637) olmalidir; harita_oku donusturur.
Yalniz numpy/scipy/rasterio/shapely/geopandas: model kodundan bagimsiz.
"""
import numpy as np

CRS = "EPSG:32637"


def harita_oku(yol, crs=CRS):
    """GeoJSON (EPSG:4326) -> hedef projeksiyonda GeoDataFrame; bos ya da gecersiz geometriler duzeltilir/atilir."""
    import geopandas as gpd
    g = gpd.read_file(yol)
    if g.crs is None:
        g = g.set_crs("EPSG:4326")
    g = g.to_crs(crs)
    g["geometry"] = g.geometry.buffer(0)  # kendini kesen halkalar
    g = g[~g.geometry.is_empty & g.geometry.notna()].reset_index(drop=True)
    return g


def _karo_kutusu(transform, shape):
    from shapely.geometry import box
    h, w = shape
    x0, y0 = transform * (0, 0)
    x1, y1 = transform * (w, h)
    return box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def kimlik_raster(gdf, transform, shape, pay_m=0.0):
    """Her pikselde (pay eklenmis) poligonun 1'den baslayan sira numarasi (gdf indeksi + 1); bina yoksa 0.
    Ust uste binen poligonlarda sonra gelen yazar."""
    from rasterio import features
    kutu = _karo_kutusu(transform, shape).buffer(pay_m + 1.0)
    idx = list(gdf.sindex.query(kutu, predicate="intersects")) if len(gdf) else []
    if not idx:
        return np.zeros(shape, np.int32)
    geoms = gdf.geometry.iloc[idx]
    if pay_m > 0:
        geoms = geoms.buffer(pay_m)
    sekiller = [(g, int(i) + 1) for g, i in zip(geoms, idx) if not g.is_empty]
    return features.rasterize(sekiller, out_shape=shape, transform=transform, fill=0, dtype="int32")


def maske(gdf, transform, shape, pay_m=0.0):
    """Bina haritasi maskesi (bool): piksel merkezi pay eklenmis bir poligonun icindeyse True."""
    return kimlik_raster(gdf, transform, shape, pay_m) > 0


def bright_maske(etiket, pay_m=0.0, piksel_m=0.3052):
    """Ust sinir: BRIGHT bina pikselleri (etiket > 0), pay_m metre yaricapli diskle genisletilmis."""
    from scipy import ndimage
    m = np.asarray(etiket) > 0
    r = int(round(pay_m / piksel_m))
    if r <= 0:
        return m
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return ndimage.binary_dilation(m, structure=(yy ** 2 + xx ** 2) <= r * r)


def uygula(p, m):
    """Maskeli olasilik: harita disinda 0."""
    return np.where(m, p, 0.0).astype(p.dtype, copy=False)


def bina_ortusme(etiket, kapsama, harita_m, harita_kimlik=None):
    """BRIGHT binalari (etiket > 0, 4-komsu bilesen; dr.teshis.binalar ile ayni tanim) icin harita ortusmesi.
    -> dizi [N, 7]: sinif (1-3), kapsama orani, alan (px), haritayla ortusen pay (0-1),
       agirlik merkezi y, x (px), en cok ortusen harita poligonunun kimligi (yoksa 0; harita_kimlik verilmezse 0)."""
    from scipy import ndimage
    comp, n = ndimage.label(np.asarray(etiket) > 0)
    if n == 0:
        return np.zeros((0, 7))
    idx = np.arange(1, n + 1)
    alan = ndimage.sum(np.ones_like(comp), comp, idx)
    kap = ndimage.sum(kapsama, comp, idx)
    ort = ndimage.sum(harita_m, comp, idx)
    oy = np.stack([ndimage.sum(etiket == k, comp, idx) for k in (1, 2, 3)], 1)
    sinif = oy.argmax(1) + 1
    cy, cx = np.array(ndimage.center_of_mass(np.ones_like(comp), comp, idx)).T
    kim = np.zeros(n)
    if harita_kimlik is not None:
        sel = (comp > 0) & (harita_kimlik > 0)
        if sel.any():
            c, k = comp[sel], harita_kimlik[sel]
            cift, sayi = np.unique(np.stack([c, k], 1), axis=0, return_counts=True)
            sira = np.lexsort((-sayi, cift[:, 0]))  # her bina icin en cok ortusen kimlik once
            cift = cift[sira]
            ilk = np.r_[True, cift[1:, 0] != cift[:-1, 0]]
            kim[cift[ilk, 0] - 1] = cift[ilk, 1]
    return np.stack([sinif, kap / alan, alan, ort / alan, cy, cx, kim], 1)


def kayma(etiket, harita_m, maks_px=40, en_az_px=2000):
    """Karo icinde BRIGHT bina maskesi ile harita maskesi arasindaki sistematik kayma (px), capraz korelasyonla.
    Harita maskesini (dy, dx) kadar kaydirinca ortusme en buyuk olan kaydirma doner. Bina pikseli en_az_px'ten
    azsa ya da harita bossa None. Pozitif dy: harita BRIGHT'a gore asagida (guneyde), pozitif dx: dogusunda."""
    from scipy.signal import fftconvolve
    a = (np.asarray(etiket) > 0).astype(np.float32)
    b = np.asarray(harita_m).astype(np.float32)
    if a.sum() < en_az_px or b.sum() < en_az_px:
        return None
    k = fftconvolve(b, a[::-1, ::-1], mode="full")  # k[i, j]: b'nin a'ya gore (i-H+1, j-W+1) kaymasi
    h, w = a.shape
    pen = k[h - 1 - maks_px:h + maks_px, w - 1 - maks_px:w + maks_px]
    i, j = np.unravel_index(int(np.argmax(pen)), pen.shape)
    return int(i - maks_px), int(j - maks_px)
