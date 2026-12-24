"""Islahiye merkezinde bugunku kural (S0) ile gecici oneri (S1, 15 m) yan yana. Siyah-beyaz baskida okunur.

  LC_ALL=C python -m scripts.yol_sekil   -> outputs/yol_kapatma_karsilastirma.png ve acik rotasiz ciftlerde engel sayisi
"""
from pathlib import Path

import networkx as nx
import numpy as np

from dr import islahiye as I
from dr import yol_kapatma as K
from scripts import yol_kapatma as Y
from scripts.model_rota_etkisi import ciftler

ROOT = Path(__file__).resolve().parents[1]


def engeller(H, cift, ceza=5000.0):
    """Acik rotasi olmayan ciftlerde en az riskli gecisteki kapali yol sayisi (clearing_route ile ayni maliyet)."""
    def m(u, v, D):
        return min(d["length"] + d.get("delay", 0.0) + (ceza if d.get("closed") else 0.0) for d in D.values())
    out = []
    for (s, t), L in zip(cift, Y.rotalar(H, cift)):
        if L is None:
            yol = nx.shortest_path(H, s, t, weight=m)
            out.append(sum(all(d.get("closed") for d in H[a][b].values()) for a, b in zip(yol[:-1], yol[1:])))
    return np.array(out)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    G = Y.graf(I.MERKEZ)
    P = Y._kutuda(I.isaretler()["kapat"], I.MERKEZ)
    cift = ciftler(G)
    fig, ax = plt.subplots(1, 2, figsize=(13, 7.2))
    for a, (s, ad) in zip(ax, (("S0", "Eski kural (S0, 25 m)"), ("S1-15", "Bırakılan öneri (S1, 15 m)"))):
        S = K.uygula(G, P, K.SECENEKLER[s])
        E = engeller(K.grafa_yaz(G, S), cift)
        for r in S:
            x, y = r["yol"]["cizgi"].xy
            a.plot(x, y, color="black" if r["kapali"] else "0.72", lw=3.2 if r["kapali"] else 1.1, zorder=3 if r["kapali"] else 2)
        for p in P:
            a.fill(*p.exterior.xy, facecolor="white", edgecolor="black", hatch="/////", lw=0.8, zorder=4)
        a.set_title("{}\n{} / {} yol kapalı, açık rota %{}".format(ad, sum(bool(r["kapali"]) for r in S), len(S),
                    "{:.1f}".format(100 - len(E) / 10).replace(".", ",")), fontsize=13)
        a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([])
        a.set_xlim(I.MERKEZ[0] - 30, I.MERKEZ[2] + 30); a.set_ylim(I.MERKEZ[1] - 30, I.MERKEZ[3] + 30)
        a.plot([I.MERKEZ[0], I.MERKEZ[0] + 200], [I.MERKEZ[1] - 12] * 2, color="black", lw=2)
        a.text(I.MERKEZ[0] + 210, I.MERKEZ[1] - 18, "200 m", fontsize=10)
        print(s, "acik rotasiz cift", len(E), "| engel medyan", np.median(E), "en cok", E.max(), "| tek engel %", 100 * (E == 1).mean())
    fig.legend(handles=[Line2D([], [], color="black", lw=3.2, label="Kapatılan yol"), Line2D([], [], color="0.72", lw=1.1, label="Açık sayılan yol"),
                        Patch(facecolor="white", edgecolor="black", hatch="/////", label="Modelin yıkık dediği bina")],
               loc="lower center", ncol=3, frameon=False, fontsize=11)
    fig.text(0.5, 0.955, "İslahiye merkezi, 1 km × 1 km, 5 Şubat 2023 yol ağı (© OpenStreetMap katkıcıları)", ha="center", fontsize=11)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.87, bottom=0.07, wspace=0.03)
    fig.savefig(ROOT / "outputs/yol_kapatma_karsilastirma.png", dpi=170)


if __name__ == "__main__":
    main()
