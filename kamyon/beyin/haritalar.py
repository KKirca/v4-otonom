"""Kullanilan haritalar: izgara (elle), turkoglu ve maras (gercek OSM)."""
import functools
import gzip
import math
import os
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from beyin.harita import Harita  # noqa: E402

GERCEK = {"turkoglu": (37.387, 36.848, 350), "maras": (37.58, 36.93, 500)}
MARAS_2023_02_05 = "57e360e425d228ad71da91975fc29990c4c305fd.json"
KLASOR = os.path.join(KOK, "veri", "harita")                # uretilen dosyalar (git'e girmez)
HAZIR = os.path.join(KOK, "haritalar")                      # donusturulmus haritalar, git'te (© OpenStreetMap katkicilari, ODbL)


def donusturucu():
    """OSM -> OpenDRIVE cevirici (hazir_kod/osm_xodr.py; bu depoda yok). Yalniz HAZIR'da olmayan harita icin gerekir."""
    sys.path.insert(0, os.path.join(KOK, "hazir_kod"))
    import osm_xodr
    return osm_xodr


def izdusum(lat0, lon0):
    return "+proj=tmerc +lat_0=%s +lon_0=%s +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs" % (lat0, lon0)


def hazir_oku(ad):
    """HAZIR klasorundeki dosyanin metni (gerekirse .gz) ya da None."""
    y = os.path.join(HAZIR, ad)
    if os.path.exists(y):
        return open(y, encoding="utf-8").read()
    return gzip.open(y + ".gz", "rt", encoding="utf-8").read() if os.path.exists(y + ".gz") else None


def izgara_osm(yol, n=4, ara=90.0, lat0=37.5, lon0=36.9):
    """n x n kavsakli, iki yonlu sokaklardan izgara; kenarlarda 60 m cikmaz uclar yok (disi halka)."""
    dl, dn = ara / 111320.0, ara / (111320.0 * math.cos(math.radians(lat0)))
    no = lambda i, j: 1000 + i * n + j
    with open(yol, "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<osm version="0.6">\n<bounds minlat="%f" minlon="%f" maxlat="%f" maxlon="%f"/>\n'
                % (lat0 - n * dl, lon0 - n * dn, lat0 + n * dl, lon0 + n * dn))
        for i in range(n):
            for j in range(n):
                f.write('<node id="%d" visible="true" version="1" lat="%.8f" lon="%.8f"/>\n'
                        % (no(i, j), lat0 + (i - (n - 1) / 2) * dl, lon0 + (j - (n - 1) / 2) * dn))
        k = 1
        for i in range(n):
            for w in ([no(i, j) for j in range(n)], [no(j, i) for j in range(n)]):
                f.write('<way id="%d" visible="true" version="1">%s<tag k="highway" v="residential"/></way>\n'
                        % (k, "".join('<nd ref="%d"/>' % q for q in w)))
                k += 1
        f.write("</osm>\n")


def osm_kaynagi(ad):
    """Haritanin Overpass onbellek dosyasi. Maras'ta onbellek_bul YANLIS tarihli dosyayi secti (262 yol; deprem oncesinde 286):
    bu yuzden rota kodunun 2023-02-05 sorgusuyla indirdigi dosya ACIKCA yazilir."""
    k = os.path.join(KOK, "veri", "afet-rota", "cache")
    if ad == "maras":
        return os.path.join(k, "tarihli", MARAS_2023_02_05)
    return donusturucu().onbellek_bul(k, *GERCEK[ad][:2])


def _xodr(ad):
    os.makedirs(KLASOR, exist_ok=True)
    yol = os.path.join(KLASOR, ad + ".xodr")
    x = None if os.path.exists(yol) else hazir_oku(ad + ".xodr")
    if x is not None:
        with open(yol + ".%d" % os.getpid(), "w", encoding="utf-8") as f:
            f.write(x)
        os.replace(f.name, yol)
    if ad == "izgara":
        lat0, lon0 = 37.5, 36.9
        if not os.path.exists(yol):
            izgara_osm(os.path.join(KLASOR, "izgara.osm"))
            open(yol, "w").write(donusturucu().cevir(os.path.join(KLASOR, "izgara.osm"), lat0, lon0))
    else:
        lat0, lon0, yari = GERCEK[ad]
        if not os.path.exists(yol):
            ox = donusturucu()
            ox.osm_yaz(osm_kaynagi(ad), os.path.join(KLASOR, ad + ".osm"), ox.kutu_yap(lat0, lon0, yari))
            open(yol, "w").write(ox.cevir(os.path.join(KLASOR, ad + ".osm"), lat0, lon0))
    return open(yol).read(), izdusum(lat0, lon0)


@functools.lru_cache(maxsize=None)
def yukle(ad):
    """'izgara', 'turkoglu', 'maras' ya da bir CARLA kasabasinin kayitli .xodr dosyasi (veri/harita/<ad>.xodr)."""
    if ad == "izgara" or ad in GERCEK:
        x, iz = _xodr(ad)
    else:
        x, iz = open(os.path.join(KLASOR, ad + ".xodr")).read(), None
    return Harita(x, ad, izdusum=iz, onbellek=KLASOR)
