"""Tum katmanlari tek grafta birlestirir (Adim 8 web arayuzu ve raporlar icin).

Kurallar (KARARLAR.md):
  EMSR: Destroyed -> kapali, Damaged -> +100 m, Possibly damaged -> +50 m ve belirsiz (K-8)   [R=25]
  Fay kirigi: R=20 m icindeki kenar kapali (K-6)
  Model isareti (dosyadan, K-18): cok emin -> kapali (neden "model"), digeri -> belirsiz + 50 m   [R=25]
  Sivilasma: Zhu 2017 > 0.10 olan kenara +1.0 x uzunluk (K-7)
Yol kapatma kurali: varsayilan "25m". "S7" (K-19 taslagi) SECENEKTIR ve yalniz MODEL_SAHALARI'nda ise yarar: model binalarina S7,
1 km genis yol agi, saha disindaki yol "bilinmiyor" (d["saha_disi"]). EMSR bloklari iki kuralda da 25 m'dir.
Sira onemli: EMSR ve fay modelden once (nedenleri korunur), sivilasma modelden sonra (ayri tehlike, ayrica eklenir).
"""
import os

import osmnx as ox
from pyproj import Transformer

from dr import model_isaret
from dr.aoi import emsr_uygula, hasar_bloklari, kutu_ve_noktalar
from dr.belirsiz import belirsiz_isaretle
from dr.islahiye import CRS, MERKEZ, kutu_derece
from dr.katmanlar import (FAY_DOSYASI, SIVILASMA_DOSYASI, fay_cizgileri, fay_kapat,
                          sivilasma_degerleri, sivilasma_geciktir)
from dr.routing import load_graph

# EMSR haritasi olmayan sahalar: kutu (bati, guney, dogu, kuzey) ve data/model_isaret/<isaret>.geojson
MODEL_SAHALARI = {
    "MARAS_MODEL": {"ad": "Kahramanmaraş (model)", "isaret": "maras",
                    "kutu": (36.924215, 37.575396, 36.935783, 37.584603),  # 2023-02-11 goruntusunun 1 km'lik karesi
                    # S7 burada BIR KEZ olculecek; olcum dosyasi yokken S7 acilmaz (sonuc onceden gorulmesin)
                    "s7_kilidi": "logs/maras_s7_olcum.json"},
    "ISLAHIYE_MODEL": {"ad": "İslahiye (model)", "isaret": "islahiye", "kutu_utm": MERKEZ}}
PAY_M = 1000.0


def saha_kutulari(aoi):
    """-> (kutu derece, kutu EPSG:32637 metre)."""
    s = MODEL_SAHALARI[aoi]
    if "kutu_utm" in s:
        return kutu_derece(s["kutu_utm"]), s["kutu_utm"]
    return s["kutu"], Transformer.from_crs("EPSG:4326", CRS, always_xy=True).transform_bounds(*s["kutu"])


def saha_disi_isaretle(G, kutu_utm):
    """Tamami saha kutusunun icinde olmayan kenara 'saha_disi' yazar: orada hasar bilinmiyor. Maliyet degismez."""
    from shapely.geometry import LineString, box
    alan, n = box(*kutu_utm), 0
    for u, v, d in G.edges(data=True):
        if not alan.covers(LineString(_kenar_xy(G, u, v, d))):
            d["saha_disi"] = True
            n += 1
    return n


def genis_saha_grafi(aoi, tarih=None, pay=PAY_M):
    """Sahanin `pay` metre genisletilmis yol agi; saha disi kenarlar isaretli."""
    kutu = saha_kutulari(aoi)[1]
    G = load_graph(*kutu_derece(kutu, pay), tarih=tarih)
    saha_disi_isaretle(G, kutu)
    return G


def saha_noktalari(aoi):
    """-> kutu (bati, guney, dogu, kuzey), A, B (kutunun %15 icerisi)."""
    W, S, E, N = saha_kutulari(aoi)[0]
    return (W, S, E, N), (S + 0.15 * (N - S), W + 0.15 * (E - W)), (N - 0.15 * (N - S), E - 0.15 * (E - W))


def saha_grafi(aoi, tarih=None):
    """MODEL_SAHALARI'ndaki saha: hicbir hasar uygulanmamis yol agi, kutu, A, B."""
    kutu, A, B = saha_noktalari(aoi)
    return load_graph(*kutu, tarih=tarih), kutu, A, B


def senaryo_kur(aoi="AOI17", veri="data/emsr648", tarih=None, R=25.0, fay=True, sivilasma=True,
                fay_R=20.0, sivilasma_esik=0.10, sivilasma_carpan=1.0, model=None, kural=model_isaret.KURALLAR[0]):
    """model: data/model_isaret/<model>.geojson adi. MODEL_SAHALARI'nda kendiliginden dolar; EMSR sahasinda verilmezse
    model katmani yoktur (eski sonuclar degismez). kural: "25m" (varsayilan) ya da "S7" (secenek)."""
    genis = model_isaret.kural_denetle(kural) == "S7" and aoi in MODEL_SAHALARI
    if aoi in MODEL_SAHALARI:
        kilit = MODEL_SAHALARI[aoi].get("s7_kilidi")
        if genis and kilit and not os.path.exists(kilit):
            raise ValueError("{} için S7 kapalı: S7 burada bir kez ölçülecek ve ölçüm henüz yapılmadı. "
                             "25 metre kuralını ya da İslahiye'yi seçin.".format(MODEL_SAHALARI[aoi]["ad"]))
        if genis:
            G, ((W, S, E, N), A, B) = genis_saha_grafi(aoi, tarih), saha_noktalari(aoi)
        else:
            G, (W, S, E, N), A, B = saha_grafi(aoi, tarih)
        model = model or MODEL_SAHALARI[aoi]["isaret"]
    else:
        (W, S, E, N), A, B = kutu_ve_noktalar(aoi, veri)
        G = load_graph(W, S, E, N, tarih=tarih)
        bloklar = hasar_bloklari(aoi, G.graph["crs"], veri)
        emsr_uygula(G, bloklar, R=R)
        for *_, d in G.edges(data=True):
            if d.get("closed"):
                d["neden"] = "hasar"
        belirsiz_isaretle(G, list(bloklar[bloklar["damage_gra"] == "Possibly damaged"].geometry), R=R)
    model_dosyasi = model_isaret.dosya(model) if model else None
    ozet = {"kural": kural if model else model_isaret.KURALLAR[0], "bilinmiyor": sum(1 for *_, d in G.edges(data=True) if d.get("saha_disi")), "aoi": aoi, "tarih": tarih or "bugun", "kenar": len(G.edges),
            "fay_kapali": 0, "sivilasma_gecikmeli": 0, "model": bool(model), "model_kapali": 0, "model_belirsiz": 0,
            "eksik_katmanlar": [ad for ad, istendi, dosya in (("fay", fay, FAY_DOSYASI),
                                                              ("sivilasma", sivilasma, SIVILASMA_DOSYASI),
                                                              ("model", model, model_dosyasi))
                                if istendi and not os.path.exists(dosya)]}
    if fay and os.path.exists(FAY_DOSYASI):
        ozet["fay_kapali"] = fay_kapat(G, fay_cizgileri(G), R=fay_R)
    if model and os.path.exists(model_dosyasi):
        ozet["model_kapali"], ozet["model_belirsiz"] = model_isaret.uygula(
            G, model_isaret.oku(model_dosyasi, G.graph["crs"]), R=R, kural=kural)
    if sivilasma and os.path.exists(SIVILASMA_DOSYASI):
        ozet["sivilasma_gecikmeli"] = sivilasma_geciktir(G, sivilasma_degerleri(G), sivilasma_esik, sivilasma_carpan)
    ozet["kapali"] = sum(1 for *_, d in G.edges(data=True) if d.get("closed"))
    ozet["gecikmeli"] = sum(1 for *_, d in G.edges(data=True) if d.get("delay", 0) > 0 and not d.get("closed"))
    ozet["belirsiz"] = sum(1 for *_, d in G.edges(data=True) if d.get("uncertain"))
    G.graph["varsayilan_A"], G.graph["varsayilan_B"] = A, B
    G.graph["kutu"] = (W, S, E, N)
    G.graph["genis"] = genis
    return G, ozet


def kenar_sinifi(d):
    if d.get("closed"):
        return "fay" if d.get("fault") else "model" if d.get("model") else "kapali"
    if d.get("uncertain"):
        return "belirsiz"
    if d.get("delay", 0) > 0:
        return "gecikmeli"
    return None


def _kenar_xy(G, u, v, d):
    if "geometry" in d:
        return list(d["geometry"].coords)
    return [(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])]


def yol_agi_geojson(G, kosul=lambda d: True):
    """Yollar tek MultiLineString (EPSG:4326): harita altligi (internet) yokken sayfa bunu cizer. kosul(d): yalniz bu kenarlar."""
    tr = Transformer.from_crs(G.graph["crs"], "EPSG:4326", always_xy=True).transform
    gorulen, cizgi = set(), []
    for u, v, d in G.edges(data=True):
        a = (min(u, v), max(u, v), round(d["length"], 2))  # cift yonlu yol bir kez
        if kosul(d) and a not in gorulen:
            gorulen.add(a)
            cizgi.append([[round(c, 6) for c in tr(x, y)] for x, y in _kenar_xy(G, u, v, d)])
    return {"type": "MultiLineString", "coordinates": cizgi}


def katman_geojson(G):
    """Kapali / fay / model / gecikmeli / belirsiz kenarlar (EPSG:4326 GeoJSON). Normal kenarlar gonderilmez."""
    tr = Transformer.from_crs(G.graph["crs"], "EPSG:4326", always_xy=True).transform
    ozellik = []
    gorulen = set()
    for u, v, k, d in G.edges(keys=True, data=True):
        sinif = kenar_sinifi(d)
        a = (min(u, v), max(u, v), sinif, round(d["length"], 2))  # cift yonlu yol bir kez; ayni kavsaklar arasindaki baska yol ayri
        if sinif is None or a in gorulen:
            continue
        gorulen.add(a)
        coords = [list(tr(x, y)) for x, y in _kenar_xy(G, u, v, d)]
        ozellik.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": coords},
                        "properties": {"sinif": sinif, "neden": d.get("neden"), "uzunluk_m": round(d["length"], 1),
                                       "gecikme_m": round(d.get("delay", 0.0), 1), "liq": d.get("liq")}})
    return {"type": "FeatureCollection", "features": ozellik}


def bilinmiyor_geojson(G):
    """Saha disindaki yollar (S7). Kapali ya da belirsiz olan kendi renginde cizilir, burada yoktur."""
    return yol_agi_geojson(G, lambda d: d.get("saha_disi") and kenar_sinifi(d) not in ("kapali", "fay", "model", "belirsiz"))


def rota_saha_disi_geojson(G, path):
    """Rotanin saha disinda kalan kisimlari; yoksa None. G: rotanin secildigi graf (rota_geojson ile ayni)."""
    p = [rota_geojson(G, [u, v])["coordinates"] for u, v in zip(path[:-1], path[1:]) if _secilen(G, u, v).get("saha_disi")]
    return {"type": "MultiLineString", "coordinates": p} if p else None


NEDEN = {"hasar": "EMSR: yıkılmış bina", "fay": "Fay kırığı", "model": "Model: yıkık bina işareti"}


def engeller(G, temizle):
    """Acik rota yokken gecisin ustundeki kapali yollar, gidis sirasiyla: no, neden, uzunluk, cizgi ve numaranin yeri (enlem, boylam)."""
    from shapely.geometry import LineString
    out = []
    for i, (u, v) in enumerate(temizle, 1):
        d, g = _secilen(G, u, v), rota_geojson(G, [u, v])
        o = LineString(g["coordinates"]).interpolate(0.5, normalized=True)
        kod = "fay" if d.get("fault") else d.get("neden") or "bilinmiyor"
        out.append({"no": i, "neden": kod, "neden_metni": NEDEN.get(kod, "Neden kaydı yok"), "uzunluk_m": round(d["length"], 1),
                    "geometri": g, "yer": [o.y, o.x]})
    return out


def _secilen(G, u, v):
    return min(G[u][v].values(), key=lambda x: x["length"] + x.get("delay", 0.0) + (1e9 if x.get("closed") else 0))


def rota_geojson(G, path):
    tr = Transformer.from_crs(G.graph["crs"], "EPSG:4326", always_xy=True).transform
    coords = []
    for u, v in zip(path[:-1], path[1:]):
        d = _secilen(G, u, v)
        xy = list(d["geometry"].coords) if "geometry" in d else [(G.nodes[u]["x"], G.nodes[u]["y"]),
                                                                  (G.nodes[v]["x"], G.nodes[v]["y"])]
        if (abs(xy[0][0] - G.nodes[u]["x"]) > 1e-6) or (abs(xy[0][1] - G.nodes[u]["y"]) > 1e-6):
            xy = xy[::-1]
        pts = [list(tr(x, y)) for x, y in xy]
        coords.extend(pts if not coords else pts[1:])
    return {"type": "LineString", "coordinates": coords}


def graf_ozet_kutusu(G):
    n = ox.graph_to_gdfs(G, edges=False)
    tr = Transformer.from_crs(G.graph["crs"], "EPSG:4326", always_xy=True).transform
    x0, y0, x1, y1 = n.total_bounds
    (lo0, la0), (lo1, la1) = tr(x0, y0), tr(x1, y1)
    return [la0, lo0, la1, lo1]
