"""Adim 8: Yerel web arayuzu (Flask + Leaflet).

Calistirma (proje kokunden):  LC_ALL=C python -m web.app   ->  http://127.0.0.1:5000
Haritada iki noktaya tikla: mavi = en kisa rota, yesil = en guvenli rota.
"""
import os
import threading

from flask import Flask, jsonify, request, send_from_directory
from pyproj import Transformer
from werkzeug.exceptions import HTTPException

from dr.belirsiz import guvenli_graf, iki_rota, rota_farki, rota_riski
from dr.overpass import OverpassHatasi
from dr.routing import clearing_route, nearest_node
from dr.model_isaret import KURALLAR, kural_denetle
from dr.senaryo import (MODEL_SAHALARI, bilinmiyor_geojson, engeller, graf_ozet_kutusu, katman_geojson, rota_geojson,
                        rota_saha_disi_geojson, yol_agi_geojson)

AOI_LISTESI = ["AOI17", "AOI16", "AOI04", *MODEL_SAHALARI]
ADLAR = {ad: s["ad"] for ad, s in MODEL_SAHALARI.items()}  # listede gorunen ad; yoksa bolge kodu
TARIHLER = {"bugun": None, "2023-02-05": "2023-02-05"}


def _varsayilan_senaryo(aoi, tarih, kural=KURALLAR[0]):
    from dr.senaryo import senaryo_kur
    return senaryo_kur(aoi, tarih=tarih, kural=kural)


def create_app(senaryo_fn=None):
    app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), "static"))
    senaryo_fn = senaryo_fn or _varsayilan_senaryo
    onbellek, kilitler = {}, {(a, t, k): threading.Lock() for a in AOI_LISTESI for t in TARIHLER for k in KURALLAR}  # bir bolge digerini bekletmez

    def senaryo(aoi, tarih_ad, kural=KURALLAR[0]):
        if aoi not in AOI_LISTESI or tarih_ad not in TARIHLER:
            raise ValueError("Bilinmeyen bölge veya tarih")
        if kural_denetle(kural) != KURALLAR[0] and aoi not in MODEL_SAHALARI:
            kural = KURALLAR[0]  # model isareti yok: kural bir sey degistirmez (EMSR bloklari 25 m)
        anahtar = (aoi, tarih_ad, kural)
        with kilitler[anahtar]:
            if anahtar not in onbellek:
                onbellek[anahtar] = senaryo_fn(aoi, TARIHLER[tarih_ad], **({} if kural == KURALLAR[0] else {"kural": kural}))
            return onbellek[anahtar]

    def on_yukle():
        """Bolgeleri arka planda sirayla hazirlar (acilista ilk secilen bolge once). Hata olursa atlar; sayfa secilince gosterir."""
        for aoi in sorted(AOI_LISTESI, key=lambda a: a == "AOI04"):  # AOI04 en buyuk yol agi: en son
            for tarih in TARIHLER:
                try:
                    senaryo(aoi, tarih)
                except Exception as e:
                    app.logger.warning("%s / %s hazirlanamadi: %s", aoi, tarih, e)
    app.on_yukle = on_yukle

    def _nokta(ad):
        try:
            lat, lon = (float(x) for x in request.args[ad].split(","))
        except (KeyError, ValueError):
            raise ValueError("'{}' parametresi 'enlem,boylam' olmalı".format(ad))
        return lat, lon

    @app.errorhandler(ValueError)
    def _hata(e):
        return jsonify({"hata": str(e)}), 400

    @app.errorhandler(OverpassHatasi)
    def _harita_yok(e):
        return jsonify({"hata": "Yol haritası alınamadı: {}".format(e)}), 503

    @app.errorhandler(Exception)
    def _beklenmeyen(e):
        if isinstance(e, HTTPException):
            return e
        app.logger.exception("Beklenmeyen hata")
        return jsonify({"hata": "Sunucu hatası: {}. Ayrıntı sunucu penceresinde.".format(type(e).__name__)}), 500

    def _kavsak_uzakligi(G, nokta):
        """Tiklanan nokta ile rotanin basladigi/bittigi en yakin kavsak arasi, metre (rota uzunluguna dahil degil)."""
        x, y = Transformer.from_crs("EPSG:4326", G.graph["crs"], always_xy=True).transform(nokta[1], nokta[0])
        n = G.nodes[nearest_node(G, *nokta)]
        return round(((n["x"] - x) ** 2 + (n["y"] - y) ** 2) ** 0.5, 1)

    @app.get("/")
    def ana_sayfa():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/bolgeler")
    def bolgeler():
        return jsonify({"bolgeler": AOI_LISTESI, "adlar": ADLAR, "tarihler": list(TARIHLER)})

    @app.get("/api/senaryo")
    def api_senaryo():
        kural = request.args.get("kural", KURALLAR[0])
        G, ozet = senaryo(request.args.get("aoi", "AOI17"), request.args.get("tarih", "bugun"), kural)
        saha = {}
        if G.graph.get("genis"):
            W, S, E, N = G.graph["kutu"]
            saha = {"saha": [S, W, N, E], "bilinmiyor": bilinmiyor_geojson(G)}
        return jsonify({**saha, "istenen_kural": kural, "ozet": ozet, "kutu": graf_ozet_kutusu(G),
                        "A": G.graph.get("varsayilan_A"), "B": G.graph.get("varsayilan_B"),
                        "katmanlar": katman_geojson(G), "yollar": yol_agi_geojson(G, lambda d: not d.get("saha_disi"))})

    @app.get("/api/rota")
    def api_rota():
        G, _ = senaryo(request.args.get("aoi", "AOI17"), request.args.get("tarih", "bugun"), request.args.get("kural", KURALLAR[0]))
        a, b = _nokta("a"), _nokta("b")
        kut = graf_ozet_kutusu(G)
        pay = 0.01
        for lat, lon in (a, b):
            if not (kut[0] - pay <= lat <= kut[2] + pay and kut[1] - pay <= lon <= kut[3] + pay):
                raise ValueError("Nokta bölgenin dışında ({:.5f}, {:.5f}). Yolların çizili olduğu alana tıklayın.".format(lat, lon))
        try:
            kappa = float(request.args.get("kappa", 3.0))
        except ValueError:
            raise ValueError("kappa sayı olmalı")
        if not 0 <= kappa <= 100:
            raise ValueError("kappa 0 ile 100 arasında olmalı")
        r = iki_rota(G, a, b, kappa=kappa)
        out = {"kappa": kappa, "kavsak_uzakligi_m": {"a": _kavsak_uzakligi(G, a), "b": _kavsak_uzakligi(G, b)},
               "fark": rota_farki(r["en_kisa"][1], r["en_guvenli"][1])}
        for ad in ("en_kisa", "en_guvenli"):
            path, risk = r[ad]
            secim = guvenli_graf(G, kappa) if ad == "en_guvenli" else G  # paralel yollardan rotanin sectigi cizilir
            out[ad] = None if path is None else {"geometri": rota_geojson(secim, path), "risk": risk,
                                                    "saha_disi": rota_saha_disi_geojson(secim, path)}
        if r["en_kisa"][0] is None:  # acik rota yok: en az temizleme gerektiren rota
            path, temizle = clearing_route(G, a, b)
            out["temizleme"] = {"geometri": rota_geojson(G, path), "kapali_segment": len(temizle), "engeller": engeller(G, temizle),
                                "risk": rota_riski(G, path), "saha_disi": rota_saha_disi_geojson(G, path),
                                "temizlenecek_m": round(sum(min(d["length"] for d in G[u][v].values())
                                                            for u, v in temizle), 1)}
        return jsonify(out)

    return app


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5000)
    a = ap.parse_args()
    print("Tarayicida acin: http://127.0.0.1:{}".format(a.port))
    uygulama = create_app()
    threading.Thread(target=uygulama.on_yukle, daemon=True).start()
    uygulama.run(host="127.0.0.1", port=a.port, debug=False, threaded=True)
