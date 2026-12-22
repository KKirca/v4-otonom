"""Adim 3: Copernicus EMS Rapid Mapping urunlerini resmi dashboard API'sinden indirir.

Kullanim: LC_ALL=C python -m scripts.fetch_emsr EMSR648 [--hedef data/emsr648] [--tur GRA] [--aoi AOI17]
Sonuc: <hedef>/<zip_adi>/... (run_emsr'nin aradigi "<veri>/*<AOI>*/*<ad>*.shp" duzeni)

API (2026-12-15 itibariyle):
  liste : https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations-info/
  detay : https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations/?code=<KOD>
  urun  : detay -> aois[].products[].downloadPath (tek urun ZIP), productsPath (hepsi tek ZIP)
Kaynak gosterimi zorunlu: "Copernicus Emergency Management Service (EMSR<kod>)".
"""
import argparse
import io
import sys
import time
import zipfile
from pathlib import Path

import requests

API = "https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api"
DENEME, TABAN = 3, 5.0


class ErisimHatasi(RuntimeError):
    pass


def _get(url, get=None, uyku=time.sleep, deneme=DENEME, taban=TABAN, **kw):
    """GET + sinirli ustel geri cekilme. 401/403/404 kalici sayilir (tekrar denenmez)."""
    get = get or (lambda u, **k: requests.get(u, timeout=120, **k))
    son = None
    for i in range(deneme):
        try:
            r = get(url, **kw)
            if r.status_code == 200:
                return r
            son = "HTTP {} {}".format(r.status_code, (r.text or "")[:120])
            if r.status_code in (401, 403, 404):
                raise ErisimHatasi("{} -> {}".format(url, son))
        except requests.RequestException as e:
            son = type(e).__name__
        if i < deneme - 1:
            uyku(taban * 2 ** i)
    raise ErisimHatasi("{} -> {} ({} deneme)".format(url, son, deneme))


def aktivasyon(kod, **kw):
    js = _get("{}/public-activations/?code={}".format(API, kod), **kw).json()
    if not js.get("results"):
        raise ErisimHatasi("{} aktivasyonu API'de yok".format(kod))
    return js["results"][0]


def urunler(akt, tur="GRA", aoi=None):
    """(aoi_no, urun_tipi, downloadPath) listesi; aoi='AOI17' gibi suzulebilir."""
    out = []
    for a in akt.get("aois", []):
        no = "AOI{:02d}".format(int(a.get("number", 0)))
        if aoi and no != aoi:
            continue
        for p in a.get("products", []):
            if p.get("downloadPath") and (tur is None or p.get("type") == tur):
                out.append((no, p["type"], p["downloadPath"]))
    return out


def indir_ve_ac(url, hedef, **kw):
    r = _get(url, **kw)
    ad = url.rstrip("/").split("/")[-1].rsplit(".", 1)[0]
    klasor = Path(hedef) / ad
    klasor.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        for uye in z.namelist():  # zip icinden disari yazmayi engelle
            if uye.startswith("/") or ".." in Path(uye).parts:
                raise ErisimHatasi("Supheli zip yolu: " + uye)
        z.extractall(klasor)
    # ic ice zip (vektor paketi ayri zip olabilir)
    for ic in list(klasor.rglob("*.zip")):
        with zipfile.ZipFile(ic) as z:
            z.extractall(ic.with_suffix(""))
    return klasor


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("kod", nargs="?", default="EMSR648")
    ap.add_argument("--hedef", default=None)
    ap.add_argument("--tur", default="GRA", help="urun tipi (GRA = hasar derecelendirme); 'hepsi' icin bos")
    ap.add_argument("--aoi", default=None)
    ap.add_argument("--yerel", nargs="*", default=None,
                    help="Hesapla elle indirilmis ZIP'ler (or. ~/Downloads/EMSR648_AOI*.zip): API yerine bunlari ac")
    a = ap.parse_args(argv)
    hedef = a.hedef or "data/{}".format(a.kod.lower())
    if a.yerel:
        for z in a.yerel:
            ad = Path(z).name.rsplit(".", 1)[0]
            veri = Path(z).read_bytes()
            k = indir_ve_ac("file://" + ad + ".zip", hedef,
                            get=lambda u, **kw: type("C", (), {"status_code": 200, "content": veri, "text": ""})())
            print(" ", ad, "->", k, "|", len(list(k.rglob("*.shp"))), "shp")
        kokler = sorted({str(f.parent.parent) for f in Path(hedef).rglob("*areaOfInterestA*.shp")})
        for kok in kokler:  # run_emsr "<veri>/*<AOI>*/*.shp" kalibini arar
            print("Dogrulama: LC_ALL=C python -m scripts.run_emsr AOI17 --veri", kok, "(beklenen 4270 m, R=25 4522 m)")
        return 0
    try:
        akt = aktivasyon(a.kod)
    except ErisimHatasi as e:
        print("ERISIM YOK:", e)
        print("Not: EMSR648 2026-12-15 itibariyle herkese acik listede yok ve detay uc noktasi kimlik istiyor.")
        print("Elle indirme: https://rapidmapping.emergency.copernicus.eu/EMSR648 (hesapla giris).")
        return 2
    liste = urunler(akt, tur=a.tur or None, aoi=a.aoi)
    print(a.kod, "|", akt.get("name"), "|", len(liste), "urun")
    for no, tip, url in liste:
        k = indir_ve_ac(url, hedef)
        print(" ", no, tip, "->", k, "|", len(list(k.rglob("*.shp"))), "shp")
    print("Kaynak: Copernicus Emergency Management Service ({})".format(a.kod))
    return 0


if __name__ == "__main__":
    sys.exit(main())
