"""Kahramanmaras kutusundaki bina izleri (OpenStreetMap, 2023-02-05 tarihli). Bir kez iner, veri/osm/maras_bina.json'a yazilir.

  ./py -m araclar.bina_indir
Istek yalniz koordinat kutusu ve tarih icerir.
"""
import json
import os
import sys
import time
import requests
from pyproj import Transformer
from beyin.haritalar import KOK, yukle

DOSYA = os.path.join(KOK, "veri", "osm", "maras_bina.json")
SUNUCU = ["https://overpass-api.de/api", "https://maps.mail.ru/osm/tools/overpass/api", "https://overpass.kumi.systems/api", "https://overpass.private.coffee/api"]


def main(tarih="2023-02-05T00:00:00Z", pay=60, dosya=DOSYA):
    h = yukle("maras")
    tr = Transformer.from_crs(h.izdusum, 4326, always_xy=True)
    (x0, y0), (x1, y1) = h.N.min(0) - pay, h.N.max(0) + pay
    q = [tr.transform(x, y) for x in (x0, x1) for y in (y0, y1)]
    k = "%.6f,%.6f,%.6f,%.6f" % (min(b for _, b in q), min(a for a, _ in q), max(b for _, b in q), max(a for a, _ in q))
    s = '[out:json][timeout:90][date:"%s"];(way["building"](%s);relation["building"](%s););out body geom;' % (tarih, k, k)
    for u in SUNUCU:
        for d in range(2):
            try:
                r = requests.post(u + "/interpreter", data={"data": s}, timeout=100, headers={"User-Agent": "python-requests"})
                j = r.json() if r.ok else None
                if j and j.get("elements") and "museum" not in str(j.get("remark", "")):
                    json.dump(j, open(dosya, "w"))
                    print(u, len(j["elements"]), "bina")
                    return 0
                print(u, r.status_code, (j or {}).get("remark", r.text[:120]) if j else r.text[:120].replace("\n", " "))
            except Exception as e:
                print(u, type(e).__name__, str(e)[:120])
            time.sleep(5)
    return 1


if __name__ == "__main__":
    if len(sys.argv) > 1:                       # baska tarih: ./py -m araclar.bina_indir 2023-04-01
        sys.exit(main(sys.argv[1] + "T00:00:00Z", dosya=DOSYA.replace(".json", "_%s.json" % sys.argv[1])))
    sys.exit(main())
