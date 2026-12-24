"""Adim 6 bina maskesi: Islahiye icin gercek hayatta bulunabilen bina haritalarini indirir (egitim yok).

Haritalar (hepsi EPSG:4326 GeoJSON, data/bina_haritalari/ altina; git disi):
  osm_20230205  OSM veritabaninin 2023-02-05T00:00:00Z hali (deprem gunu, K-5)
  osm_20230220  OSM 2023-02-20T00:00:00Z (HOT haritalama kampanyasindan sonra)
  osm_bugun     OSM bugun
  ms            Microsoft Global ML Building Footprints (dataset-links.csv'den Turkiye quadkey dosyalari)
OSM istekleri dr/overpass.istek uzerinden gider (sunucu listesi, sinirli tekrar, onbellek; K-4).
Kullanim: LC_ALL=C python -m scripts.bina_haritalari [--sadece osm_bugun ms ...]
          LC_ALL=C python -m scripts.bina_haritalari --saha maras   # son olcum sahasi: yalniz Microsoft -> ms_<saha>.geojson
"""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

import requests

from dr import overpass
from dr import teshis as T

ROOT = Path(__file__).resolve().parents[1]
HEDEF = ROOT / "data" / "bina_haritalari"
PAY_DERECE = 0.003  # kutuya ~300 m pay (kenar karolarindaki binalar kesilmesin)
TARIHLER = {"osm_20230205": "2023-02-05T00:00:00Z", "osm_20230220": "2023-02-20T00:00:00Z", "osm_bugun": None}
MS_LINKS = "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv"
UA = {"User-Agent": "python-requests"}


def islahiye_kutusu():
    r = T.islahiye_satirlari(ROOT / "data/bright/karolar.csv")
    w = min(float(x["west"]) for x in r) - PAY_DERECE
    s = min(float(x["south"]) for x in r) - PAY_DERECE
    e = max(float(x["east"]) for x in r) + PAY_DERECE
    n = max(float(x["north"]) for x in r) + PAY_DERECE
    return w, s, e, n


def saha_kutusu(saha):
    """Son olcum sahasi: kontrol kareleri (inputs/kontrol) ve BRIGHT karolarinin (maras: Kahramanmaras) ortak kutusu."""
    import rasterio
    from rasterio.warp import transform_bounds
    kutular = []
    for yol in sorted((ROOT / "inputs/kontrol").glob(saha + "_*.tif")):
        with rasterio.open(yol) as r:
            kutular.append(transform_bounds(r.crs, "EPSG:4326", *r.bounds))
    if saha == "maras":
        with open(ROOT / "data/bright/karolar.csv") as f:
            kutular += [tuple(float(x[k]) for k in ("west", "south", "east", "north"))
                        for x in csv.DictReader(f) if x["sehir"] == "Kahramanmaras"]
    if not kutular:
        raise RuntimeError("inputs/kontrol altinda {} karesi yok; once scripts.kontrol_sahasi".format(saha))
    w, s, e, n = (f(k[i] for k in kutular) for i, f in enumerate((min, min, max, max)))
    return w - PAY_DERECE, s - PAY_DERECE, e + PAY_DERECE, n + PAY_DERECE


def osm_sorgu(kutu, tarih=None):
    w, s, e, n = kutu
    tar = '[date:"{}"]'.format(tarih) if tarih else ""
    bb = "{:.6f},{:.6f},{:.6f},{:.6f}".format(s, w, n, e)
    return ('[out:json][timeout:300]{t};(way["building"]({b});relation["building"]({b}););out geom;'
            .format(t=tar, b=bb))


def osm_geojson(js):
    """Overpass 'out geom' cevabi -> GeoJSON FeatureCollection (way: kapali halka; relation: outer halkalar)."""
    feats = []
    for el in js["elements"]:
        if el["type"] == "way" and "geometry" in el:
            halka = [[p["lon"], p["lat"]] for p in el["geometry"]]
            if len(halka) >= 4 and halka[0] == halka[-1]:
                feats.append({"type": "Feature", "properties": {"osm": "w%d" % el["id"]},
                              "geometry": {"type": "Polygon", "coordinates": [halka]}})
        elif el["type"] == "relation":
            dis = [[[p["lon"], p["lat"]] for p in m["geometry"]] for m in el.get("members", [])
                   if m.get("role") == "outer" and m.get("geometry")]
            dis = [h for h in dis if len(h) >= 4 and h[0] == h[-1]]
            if dis:
                feats.append({"type": "Feature", "properties": {"osm": "r%d" % el["id"]},
                              "geometry": {"type": "MultiPolygon", "coordinates": [[h] for h in dis]}})
    return {"type": "FeatureCollection", "features": feats}


def quadkey(lat, lon, z=9):
    import math
    x = int((lon + 180) / 360 * 2 ** z)
    s = math.sin(math.radians(lat))
    y = int((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * 2 ** z)
    q = ""
    for i in range(z, 0, -1):
        d, m = 0, 1 << (i - 1)
        d += 1 if x & m else 0
        d += 2 if y & m else 0
        q += str(d)
    return q


def ms_indir(kutu):
    w, s, e, n = kutu
    qk = {quadkey(lat, lon) for lat in (s, n) for lon in (w, e)}
    r = requests.get(MS_LINKS, timeout=120, headers=UA); r.raise_for_status()
    satir = [x for x in csv.DictReader(io.StringIO(r.text)) if x["QuadKey"] in qk]
    tr = [x for x in satir if x["Location"] == "Turkey"]
    print("MS quadkey:", sorted(qk), "| bulunan:", [(x["Location"], x["QuadKey"], x["Size"]) for x in satir])
    if not tr:
        raise RuntimeError("dataset-links.csv'de Turkiye icin bu quadkey'ler yok: {}".format(sorted(qk)))
    feats = []
    for x in tr:
        g = requests.get(x["Url"], timeout=600, headers=UA); g.raise_for_status()
        for line in gzip.decompress(g.content).decode("utf-8").splitlines():
            f = json.loads(line)
            xs = [c[0] for c in f["geometry"]["coordinates"][0]]; ys = [c[1] for c in f["geometry"]["coordinates"][0]]
            if max(xs) >= w and min(xs) <= e and max(ys) >= s and min(ys) <= n:
                feats.append({"type": "Feature", "properties": f.get("properties", {}), "geometry": f["geometry"]})
    return {"type": "FeatureCollection", "features": feats}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sadece", nargs="*")
    ap.add_argument("--saha", choices=["maras", "adiyaman"])
    a = ap.parse_args(argv)
    HEDEF.mkdir(parents=True, exist_ok=True)
    if a.saha:
        fc = ms_indir(saha_kutusu(a.saha))
        (HEDEF / "ms_{}.geojson".format(a.saha)).write_text(json.dumps(fc))
        print("ms_{}: {} bina".format(a.saha, len(fc["features"])))
        return
    kutu = islahiye_kutusu()
    print("kutu (w,s,e,n):", kutu)
    adlar = a.sadece or list(TARIHLER) + ["ms"]
    for ad in adlar:
        try:
            if ad == "ms":
                fc = ms_indir(kutu)
            else:
                js = overpass.istek({"data": osm_sorgu(kutu, TARIHLER[ad])})
                print(ad, "osm3s:", js.get("osm3s", {}).get("timestamp_osm_base"), "| eleman:", len(js["elements"]))
                fc = osm_geojson(js)
            (HEDEF / (ad + ".geojson")).write_text(json.dumps(fc))
            print("{}: {} bina -> {}".format(ad, len(fc["features"]), HEDEF / (ad + ".geojson")), flush=True)
        except Exception as e:  # biri alinamazsa nedenini yaz, devam et
            print("{}: ALINAMADI: {}: {}".format(ad, type(e).__name__, str(e)[:500]), flush=True)


if __name__ == "__main__":
    main()
