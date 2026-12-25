"""Adim 6: HOTOSM Turkey Destroyed Buildings (HDX, ODbL) + Maxar -> egitim karolari (model calistirmaz).

Yalniz Nurdagi, Kirikhan, Elbistan. Goruntu: depremden sonraki 10 gun icindeki Maxar (acik katalog, CC BY-NC 4.0).
Etiket (0,305 m, 1024 px karo): 1 = enkaz poligonu, 0 = her bina ve poligondan >= 10 m uzaktaki zemin,
  255 = bilinmiyor (isaretsiz bina ve 10 m cevresi; kayipta yok sayilir), ayrica 'bina' bandi: isaretsiz bina = 1.
Bina haritasi: Microsoft + OSM (2023-02-20) + OSM bugun birlesimi (herhangi birinde varsa bina).
Kayma: (a) poligonlar, (b) bina haritasi icin; +-12 m icinde kaydirilip goruntuyle uyumun en iyi oldugu yer.
Kullanim: LC_ALL=C python -m scripts.hotosm_hazirla
Cikti: data/hotosm/{karolar.csv, karo/*.npz} (git disi), outputs/hotosm_kontrol.jpg
"""
import csv
import json
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio import features
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from scipy.signal import fftconvolve
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[1]
HAM, KARO = ROOT / "data/hotosm/ham", ROOT / "data/hotosm/karo"
SEHIRLER = {"Nurdagi": (36.68, 37.13, 36.80, 37.22), "Kirikhan": (36.28, 36.44, 36.42, 36.55),
            "Elbistan": (37.10, 38.13, 37.28, 38.27)}
ILK, SON = "2023-02-06", "2023-02-16"
PX, BOY, CRS, ZEMIN_M, ARA = 0.305, 1024, "EPSG:32637", 10.0, 40  # ARA: kayma aramasi, piksel (~12 m)


def poligonlar():
    g = gpd.read_file(HAM / "hotosm_tur_destroyed_buildings_polygons_geojson.geojson")
    c = g.representative_point()
    out = {k: g[c.x.between(w, e) & c.y.between(s, n)].to_crs(CRS).reset_index(drop=True) for k, (w, s, e, n) in SEHIRLER.items()}
    for k in out:
        out[k]["geometry"] = out[k].geometry.buffer(0)
    return out


def bina_haritasi(sehir, poli):
    """Microsoft + OSM birlesimi; indirilen dosya data/hotosm/ham altinda saklanir."""
    from dr import overpass
    from scripts.bina_haritalari import ms_indir, osm_geojson, osm_sorgu
    b = poli.to_crs(4326).total_bounds
    kutu = (b[0] - .005, b[1] - .005, b[2] + .005, b[3] + .005)
    parca = []
    for ad, fn in (("ms", lambda: ms_indir(kutu)),
                   ("osm_20230220", lambda: osm_geojson(overpass.istek({"data": osm_sorgu(kutu, "2023-02-20T00:00:00Z")}))),
                   ("osm_bugun", lambda: osm_geojson(overpass.istek({"data": osm_sorgu(kutu)})))):
        yol = HAM / "{}_{}.geojson".format(sehir.lower(), ad)
        try:
            if not yol.exists():
                yol.write_text(json.dumps(fn()))
            g = gpd.read_file(yol).set_crs(4326, allow_override=True).to_crs(CRS)
            g["geometry"] = g.geometry.buffer(0); g["harita"] = ad
            parca.append(g[~g.geometry.is_empty][["harita", "geometry"]]); print(sehir, ad, len(g), "bina", flush=True)
        except Exception as e:
            print(sehir, ad, "ALINAMADI", type(e).__name__, str(e)[:200], flush=True)
    return pd.concat(parca, ignore_index=True)


def raster(geoms, tr, boy=BOY):
    geoms = [g for g in geoms if not g.is_empty]
    return features.rasterize(geoms, out_shape=(boy, boy), transform=tr).astype(np.uint8) if geoms else np.zeros((boy, boy), np.uint8)


def etiketle(poli, bina, tr, boy=BOY):
    """-> etiket (1 enkaz, 0 uzak zemin, 255 bilinmiyor), isaretsiz bina maskesi. poli, bina: geometri listeleri."""
    enkaz, b = raster(poli, tr, boy), raster(bina, tr, boy)
    yakin = raster([g.buffer(ZEMIN_M) for g in list(poli) + list(bina)], tr, boy)
    e = np.where(yakin > 0, 255, 0).astype(np.uint8)
    e[enkaz > 0] = 1
    return e, ((b > 0) & (enkaz == 0)).astype(np.uint8)


def kayma(maske, goruntu, ara=ARA):
    """Maskeyi (dy, dx) piksel kaydirinca goruntu ortalamasi en cok artan yer ve tepenin z degeri."""
    m = maske.astype(np.float64); m -= m.mean(); g = goruntu.astype(np.float64); g -= g.mean()
    k = fftconvolve(g, m[::-1, ::-1], mode="same")
    c = np.array(k.shape) // 2  # sifir kayma
    p = k[c[0] - ara:c[0] + ara + 1, c[1] - ara:c[1] + ara + 1]
    i, j = np.unravel_index(int(np.argmax(p)), p.shape)
    return int(i - ara), int(j - ara), float((p.max() - p.mean()) / (p.std() + 1e-9)), p


def doku(x):
    """Yerel gradyan gucu: enkaz parcali, pürüzlü gorunur."""
    g = cv2.cvtColor(x, cv2.COLOR_RGB2GRAY).astype(np.float32)
    d = np.minimum(np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)), 400)
    return d


def main():
    KARO.mkdir(parents=True, exist_ok=True)
    m = gpd.read_file(HAM / "maxar.geojson")
    m["gun"] = m["datetime"].astype(str).str[:10]
    satirlar, onizleme = [], {}
    for sehir, poli in poligonlar().items():
        q = m[m.gun.between(ILK, SON) & m.intersects(box(*poli.to_crs(4326).total_bounds))].to_crs(CRS)
        print("{}: {} poligon, {} uygun Maxar karosu".format(sehir, len(poli), len(q)), flush=True)
        if not len(q):
            continue
        bina = bina_haritasi(sehir, poli)
        a = BOY * PX
        cx, cy = poli.geometry.centroid.x, poli.geometry.centroid.y
        hucre = sorted({(int(math.floor(x / a)), int(math.floor(y / a))) for x, y in zip(cx, cy)})

        def bir(h):
            tr = from_origin(h[0] * a, (h[1] + 1) * a, PX, PX)
            kut = box(h[0] * a, h[1] * a, (h[0] + 1) * a, (h[1] + 1) * a)
            aday = []
            for cid, grup in q[q.intersects(kut)].groupby("catalog_id"):
                x = np.zeros((BOY, BOY, 3), np.uint8)
                for u in grup.visual:
                    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=3, GDAL_HTTP_RETRY_DELAY=2):
                        with rasterio.open("/vsicurl/" + u) as s, WarpedVRT(s, crs=CRS, transform=tr, width=BOY, height=BOY,
                                                                           resampling=Resampling.bilinear) as v:
                            y = np.moveaxis(v.read([1, 2, 3]), 0, -1)
                    bos = x.max(-1) == 0
                    x[bos] = y[bos]
                r = grup.iloc[0]
                aday.append((cid, r["gun"], float(r["view:off_nadir"]), float(r["gsd"]), x))
            ic = poli[poli.intersects(kut)]; bi = bina[bina.intersects(kut.buffer(ZEMIN_M))]
            icg = poli[poli.intersects(kut.buffer(ZEMIN_M))]
            return h, tr, aday, len(ic), etiketle(list(icg.geometry), list(bi.geometry), tr), raster(list(bi[bi.harita == "ms"].geometry), tr)
        with ThreadPoolExecutor(12) as ex:
            for h, tr, aday, n, (e, isz), msm in ex.map(bir, hucre):
                for cid, gun, aci, gsd, x in aday:
                    dolu = x.max(-1) > 0
                    hsv = cv2.cvtColor(x, cv2.COLOR_RGB2HSV)
                    bulut = float(((hsv[..., 2] > 215) & (hsv[..., 1] < 30))[dolu].mean()) if dolu.any() else 1.0
                    d = doku(x)
                    pk, bk = kayma(e == 1, d), kayma(cv2.morphologyEx(msm, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)), d)
                    ad = "{}_{}_{}_{}".format(sehir.lower(), h[0], h[1], cid)
                    np.savez_compressed(KARO / (ad + ".npz"), x=x, etiket=e, bina=isz, tr=np.array(tr)[:6])
                    satirlar.append(dict(karo=ad, sehir=sehir, catalog_id=cid, tarih=gun, aci=aci, gsd=gsd, enkaz_poligon=n,
                                         enkaz_px=int((e == 1)[dolu].sum()), dolu=round(float(dolu.mean()), 3), parlak=round(bulut, 3),
                                         ort=round(float(x[dolu].mean()) if dolu.any() else 0, 1), std=round(float(x[dolu].std()) if dolu.any() else 0, 1),
                                         poli_dy=pk[0], poli_dx=pk[1], poli_z=round(pk[2], 2), bina_dy=bk[0], bina_dx=bk[1], bina_z=round(bk[2], 2)))
                    T = onizleme.setdefault((sehir, cid), [0, 0]); T[0] = T[0] + pk[3]; T[1] = T[1] + bk[3]
    for (s, c), (p, b) in onizleme.items():
        for ad, k in (("enkaz poligonu", p), ("Microsoft bina kenari", b)):
            i, j = np.unravel_index(int(np.argmax(k)), k.shape)
            print("{} {} | {} kaymasi (butun karolar birlikte): kuzey-guney {:+.1f} m, dogu-bati {:+.1f} m, z {:.1f}".format(
                s, c, ad, -(i - ARA) * PX, (j - ARA) * PX, (k.max() - k.mean()) / k.std()))
    with open(ROOT / "data/hotosm/olcum.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(satirlar[0])); w.writeheader(); w.writerows(satirlar)
    print(len(satirlar), "karo-cekim yazildi")


if __name__ == "__main__":
    main()
