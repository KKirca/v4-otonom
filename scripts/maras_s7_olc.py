"""Kahramanmaras'ta S7'nin TEK SEFERLIK olcumu (yontem docs/YOL_KAPATMA.md, Bolum 11; olcumden once yazildi). Model CALISMAZ.

  LC_ALL=C python -m scripts.maras_s7_olc --onay K-19      -> logs/maras_s7_olcum.md ve .json
Calismasi icin: KARARLAR.md'de K-19 satiri olmali ve olcum daha once yapilmamis olmali. SONUC KURALI DEGISTIRMEZ, yalniz raporlanir.
25 m ve S7 ayni 1 km genis yol aginda, ayni 1000 kavsak ciftinde (scripts/model_rota_etkisi.py ile ayni ciftler) karsilastirilir.
Gercek yikik binalar (BRIGHT) yalniz olcu icindir, rotaya girmez.
"""
import argparse
import json
import re
from pathlib import Path

import networkx as nx
import numpy as np

from dr import model_isaret as M
from dr import yol_kapatma as K
from dr.belirsiz import rota_riski
from dr.routing import edge_cost
from scripts.model_rota_etkisi import N, TOHUM, ciftler, f

ROOT = Path(__file__).resolve().parents[1]
SAHA, TARIH, ONAY, YAKIN_M = "MARAS_MODEL", "2023-02-05", "K-19", 25.0
AD = {"25m": "25 m (varsayılan)", "S7": "S7"}


def cikti(kok=ROOT):
    from dr.senaryo import MODEL_SAHALARI
    p = Path(kok) / MODEL_SAHALARI[SAHA]["s7_kilidi"]
    return p, p.with_suffix(".md")


def izin_denetle(onay, kok=ROOT):
    if onay != ONAY:
        raise SystemExit("REDDEDILDI: Kahramanmaras S7 ile bir kez olculur; --onay {} gerekir.".format(ONAY))
    if not re.search(r"^{} \|".format(ONAY), (Path(kok) / "KARARLAR.md").read_text(encoding="utf-8"), re.M):
        raise SystemExit("REDDEDILDI: KARARLAR.md'de {} yok. Once karar yazilmali.".format(ONAY))
    if any(p.exists() for p in cikti(kok)):
        raise SystemExit("REDDEDILDI: olcum zaten yapilmis ({}).".format(cikti(kok)[0].name))


def rota(G, s, t):
    """En kisa rotanin (uzunluk + gecikme; edge_cost degismez) olculeri; acik rota yoksa None."""
    try:
        return rota_riski(G, nx.shortest_path(G, s, t, weight=edge_cost))
    except nx.NetworkXNoPath:
        return None


def olc(G, isaret, yikik, cift):
    """G: genis yol agi, 'saha_disi' isaretli, hasarsiz. -> {kural: olculer}. Uc durum birbirini dislar ve toplami cift sayisidir."""
    from shapely.strtree import STRtree
    temiz = [rota(G, s, t) for s, t in cift]
    agac = STRtree(yikik) if len(yikik) else None
    R, out = {}, {}
    for kural in M.KURALLAR:
        H = G.copy()
        M.uygula(H, isaret, kural=kural)
        R[kural] = [rota(H, s, t) for s, t in cift]
        Y = K.yollar(H)
        kapali = [y for y in Y if y["d"].get("closed")]
        var = [r for r in R[kural] if r]
        tam = [r for r in var if not r["belirsiz_m"]]
        out[kural] = {"cift": len(cift), "tam_acik": len(tam), "belirsizden": len(var) - len(tam), "rotasiz": len(cift) - len(var),
                      "disaridan": sum(r["saha_disi_m"] > 0 for r in var), "tam_acik_disaridan": sum(r["saha_disi_m"] > 0 for r in tam),
                      "yol": len(Y), "kapanan": len(kapali), "belirsiz_yol": sum(bool(y["d"].get("uncertain")) for y in Y),
                      "kapanan_yikik_yakin": sum(agac is not None and len(agac.query(y["cizgi"], predicate="dwithin", distance=YAKIN_M)) > 0 for y in kapali)}
    ortak = [i for i in range(len(cift)) if temiz[i] and all(R[k][i] for k in R)]
    for k in R:
        fark = [R[k][i]["uzunluk_m"] - temiz[i]["uzunluk_m"] for i in ortak]
        out[k].update(ortak=len(ortak), uzama_m=float(np.mean(fark)) if fark else None)
    return out


def rapor(S, bilgi):
    y = lambda a, b: "{} / {} (%{})".format(a, b, f(100 * a / b, 1) if b else "—")
    satir = [("Tamamen açık rota (belirsiz yol yok)", lambda s: y(s["tam_acik"], s["cift"])),
             ("— bunlardan saha dışından geçen (hasar bilinmiyor)", lambda s: str(s["tam_acik_disaridan"])),
             ("Belirsiz yoldan geçen rota", lambda s: y(s["belirsizden"], s["cift"])),
             ("Rotasız çift", lambda s: y(s["rotasiz"], s["cift"])),
             ("Saha dışından geçen rota, toplam", lambda s: y(s["disaridan"], s["tam_acik"] + s["belirsizden"])),
             ("Ortalama uzama (iki kuralda da rotası olan {} çift)".format(S["S7"]["ortak"]), lambda s: "—" if s["uzama_m"] is None else f(s["uzama_m"], 1) + " m"),
             ("Kapanan yol", lambda s: y(s["kapanan"], s["yol"])),
             ("— yanında ({} m) gerçek yıkık bina olan".format(f(YAKIN_M)), lambda s: y(s["kapanan_yikik_yakin"], s["kapanan"])),
             ("Belirsiz yol", lambda s: y(s["belirsiz_yol"], s["yol"]))]
    out = ["# {}: 25 m ile S7 yan yana\n".format(bilgi["baslik"]),
           "**Bu sonuç kuralı değiştirmez, yalnız raporlanır** (docs/YOL_KAPATMA.md, Bölüm 11).\n",
           "Harita {}, 1 km geniş yol ağı ({} kavşak), {} çift (tohum {}). Geniş ağda bulunmadığı için en yakın kavşağa taşınan kavşak: {}.\n".format(
               bilgi["tarih"], bilgi["kavsak"], S["S7"]["cift"], TOHUM, bilgi["tasinan"]),
           "| Ölçü | " + " | ".join(AD[k] for k in S) + " |", "|---|" + "---|" * len(S)]
    out += ["| {} | {} |".format(ad, " | ".join(g(s) for s in S.values())) for ad, g in satir]
    return "\n".join(out) + "\n"


def yukle():
    """Gercek veri. -> dar yol agi (ciftler icin), genis yol agi, isaretler, BRIGHT yikik binalari"""
    import pyproj  # noqa: F401
    from shapely.geometry import box

    from dr.senaryo import MODEL_SAHALARI, PAY_M, genis_saha_grafi, saha_grafi, saha_kutulari
    from scripts.model_rota_etkisi import yikik_binalar
    dar, genis = saha_grafi(SAHA, TARIH)[0], genis_saha_grafi(SAHA, TARIH)
    if any(pyproj.CRS(G.graph["crs"]).to_epsg() != 32637 for G in (dar, genis)):
        raise SystemExit("beklenmeyen graf projeksiyonu")
    return dar, genis, M.oku(ROOT / M.dosya(MODEL_SAHALARI[SAHA]["isaret"]), genis.graph["crs"]), \
        yikik_binalar(box(*saha_kutulari(SAHA)[1]).buffer(PAY_M))


def main(argv=None, kok=ROOT):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--onay", default="")
    izin_denetle(p.parse_args(argv).onay, kok)
    from scripts.yol_kapatma import esle
    dar, genis, isaret, yikik = yukle()
    cift, tasinan = esle(ciftler(dar, N, TOHUM), dar, genis)
    S = olc(genis, isaret, yikik, cift)
    metin = rapor(S, {"baslik": "Kahramanmaraş", "tarih": TARIH, "kavsak": len(genis), "tasinan": tasinan})
    js, md = cikti(kok)
    md.write_text(metin, encoding="utf-8")
    with open(js, "x", encoding="utf-8") as d:  # var olan olcumun uzerine yazilmaz; bu dosya web'deki S7 kilidini de acar
        json.dump({"tasinan": tasinan, "kural": S}, d, ensure_ascii=False, indent=1)
    print(metin)


if __name__ == "__main__":
    main()
