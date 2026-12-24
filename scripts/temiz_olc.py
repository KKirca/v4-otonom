"""Adim 6 temiz egitim olcumu: YALNIZ Islahiye. Olcut DURUM.md'de (2026-12-24, egitimden once).

Asamalar (sirayla):
  LC_ALL=C python -m scripts.temiz_olc maske                         # Microsoft maskeleri (pay 0, 3, 5 m)
  LC_ALL=C python -m scripts.temiz_olc olc temiz_seed1 [...]          # checkpoints/<ad>.pth
  (quakedmg ortami) LC_ALL=C python -m scripts.temiz_olc d1           # dis projenin xBD modeli, once+sonra
  LC_ALL=C python -m scripts.temiz_olc rapor > logs/temiz_rapor.md
post_best ve bright_post sayimlari outputs/bina_maske/olcum.npz'den okunur (yeniden olculmez).
"""
import sys
from pathlib import Path

import numpy as np

from dr import teshis as T

ROOT = Path(__file__).resolve().parents[1]
DIS = Path.home() / "dis_repolar" / "quake-damage-tr"
CIKTI = ROOT / "outputs" / "temiz"
VARYANT = ["maskesiz", "ms_0", "ms_3", "ms_5"]
ORTUSME = 0.30


def satirlar():
    return T.islahiye_satirlari(ROOT / "data/bright/karolar.csv")


def maske_yaz():
    import rasterio
    from dr import bina_maske as B
    g = B.harita_oku(ROOT / "data/bina_haritalari/ms.geojson")
    M = []
    for r in satirlar():
        with rasterio.open(DIS / "data/raw/bright/target/{}_building_damage.tif".format(r["tile"])) as s:
            M.append([np.packbits(B.maske(g, s.transform, s.shape, p)) for p in (0.0, 3.0, 5.0)])
    CIKTI.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CIKTI / "maske.npz", m=np.array(M))


def olc(ad, tahmin):
    """tahmin(post, pre) -> olasilik (H, W). Cikti: sayim [V, K, 4, E], bina olasiliklari [V, N]."""
    from concurrent.futures import ThreadPoolExecutor
    M = np.load(CIKTI / "maske.npz")["m"]
    S, top, sabit, bp, bk = [], [], [], [], []

    def say(is_):
        i, p, e, kap = is_
        ms = [np.ones(e.shape, bool)] + [np.unpackbits(m).reshape(e.shape).astype(bool) for m in M[i]]
        q = [np.where(m, p, 0).astype(np.float32) for m in ms]
        b = [T.binalar(x, e, kap) for x in q]
        return i, [T.karo_sayimlari(x, e, kap)[0] for x in q], T.karo_sayimlari(p, e, kap)[1], b[0], np.stack([x[:, 1] for x in b])
    with ThreadPoolExecutor(6) as ex:
        isler = []
        for i, r in enumerate(satirlar()):
            post, pre, e, kap = T.karo_yukle(r, DIS)
            isler.append(ex.submit(say, (i, tahmin(post, pre), e, kap)))
        for f in isler:
            i, s, t, b, p = f.result()
            S.append(s); top.append(t); sabit.append(b); bp.append(p); bk.append(np.full(len(b), i))
    np.savez_compressed(CIKTI / (ad + ".npz"), sayim=np.stack(S).transpose(1, 0, 2, 3), toplam=np.stack(top),
                        bina=np.concatenate(sabit), bina_p=np.concatenate(bp, 1), bina_karo=np.concatenate(bk))
    print("yazildi", ad, flush=True)


def unet_olc(ad):
    import torch
    from dr.temiz_model import yukle
    from scripts.teshis import olasilik
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    m = yukle(ROOT / "checkpoints" / (ad + ".pth"), dev)
    olc(ad, lambda post, pre: olasilik(m, post, dev))


def d1_olc():
    import onnxruntime as ort
    from scripts.teshis_d1 import MEAN, MODEL, STD
    o = ort.SessionOptions(); o.intra_op_num_threads = 10
    s = ort.InferenceSession(str(MODEL), o, providers=["CPUExecutionProvider"])
    n = lambda im: ((im.astype(np.float32) - MEAN) / STD).transpose(2, 0, 1)[None].copy()

    def f(post, pre):
        l = s.run(None, {"pre": n(pre), "post": n(post)})[0][0]
        e = np.exp(l - l.max(0, keepdims=True))
        return (e[3] / e.sum(0)).astype(np.float32)
    olc("d1", f)


# ---------------------------------------------------------------- rapor
def yukle_olcum(ad):
    """-> sayim [V, K, 4, E], toplam [K, 4], bina, bina_p [V, N], bina_karo"""
    p = CIKTI / (ad + ".npz")
    if p.exists():
        d = np.load(p)
        return d["sayim"], d["toplam"], d["bina"], d["bina_p"], d["bina_karo"]
    d = np.load(ROOT / "outputs/bina_maske/olcum.npz")
    i = list(d["modeller"]).index(ad); v = [list(d["varyantlar"]).index(x) for x in VARYANT]
    return d["sayim"][i][v], d["toplam"], d["bina"], d["bina_p"][i][v], d["bina_karo"]


def sahne_disi(o, sahne, varyantlar):
    """Bolum 0 kurali: (varyant, esik) bir sahnede secilir, diger ikisinin birlesiminde olculur. -> uc secimin listesi."""
    sayim, toplam, bina, bp, bk = o
    out = []
    for s in dict.fromkeys(sahne):
        m = sahne == s
        en = max(((lambda d: (d.max(), -v, int(d.argmax())))(T.piksel_puan(sayim[v][m].sum(0), toplam[m].sum(0))[0]) for v in varyantlar))
        v, k = -en[1], en[2]
        d, p, r = (x[k] for x in T.piksel_puan(sayim[v][~m].sum(0), toplam[~m].sum(0)))
        sel = (bina[:, 2] >= T.BINA_KAPSAMA) & ~m[bk]
        b = T.bina_puan(np.stack([bina[sel, 0], bp[v][sel]], 1))
        out.append(dict(sahne=str(s), v=VARYANT[v], esik=float(T.ESIKLER[k]), dice=float(d), p=float(p), r=float(r),
                        bp=float(b["precision"][k]), br=float(b["recall"][k])))
    return out


def ozet(ad, sahne):
    o = yukle_olcum(ad)
    sayim, toplam, bina, bp, _ = o
    j = int(np.flatnonzero(np.isclose(T.ESIKLER, 0.5))[0])
    iyi = bina[:, 2] >= T.BINA_KAPSAMA
    s = {}
    for ek, v, vs in (("suzgecsiz", 0, [0]), ("suzgecli", 2, [1, 2, 3])):
        d, p, r = (x[j] for x in T.piksel_puan(sayim[v].sum(0), toplam.sum(0)))
        b = T.bina_puan(np.stack([bina[iyi, 0], bp[v][iyi]], 1))
        k = sahne_disi(o, sahne, vs)
        s[ek] = dict(dice=float(d), p=float(p), r=float(r), bp=float(b["precision"][j]), br=float(b["recall"][j]), tp=int(b["tp"][j]),
                     sd=float(np.mean([x["dice"] for x in k])), secim=k)
    enk = iyi & (bina[:, 0] == 3)
    s["silinen"] = int((enk & (bp[0] > 0.5) & ~(bp[2] > 0.5)).sum())
    return s


def rapor():
    from scripts.teshis import sahne_bilgisi
    r = satirlar(); bilgi = sahne_bilgisi(r)
    sahne = np.array([bilgi[x["tile"]][0] for x in r])
    gruplar = [("temiz", ["temiz_seed1", "temiz_seed2", "temiz_seed3"]),
               ("temiz_hotosm (aday)", ["temiz_hotosm_seed1", "temiz_hotosm_seed2", "temiz_hotosm_seed3"]),
               ("post_best", ["post_best"]), ("bright_post", ["bright_post_seed1", "bright_post_uzun_seed2", "bright_post_seed3"]),
               ("d1", ["d1"])]
    f = lambda x, n=3: "{:.{}f}".format(x, n).replace(".", ",")
    ms = lambda v: f(np.mean(v)) if len(v) == 1 else "{} ± {}".format(f(np.mean(v)), f(np.std(v, ddof=1)))
    var = lambda a: a in ("post_best",) or a.startswith("bright_post") or (CIKTI / (a + ".npz")).exists()
    O = {a: ozet(a, sahne) for _, g in gruplar for a in g if var(a)}
    K = [("dice", "Dice"), ("p", "P"), ("r", "R"), ("sd", "sahne disi Dice"), ("bp", "bina P"), ("br", "bina R")]
    for ek, ad in (("suzgecsiz", "Suzgecsiz"), ("suzgecli", "Microsoft suzgeci (esik 0,5 sutunlari 3 m payla)")):
        print("\n## {}\n\n| model | {} |\n|{}".format(ad, " | ".join(k for _, k in K), "---|" * (len(K) + 1)))
        for g, l in gruplar:
            l = [a for a in l if a in O]
            for a in l:
                print("| {} | {} |".format(a, " | ".join(f(O[a][ek][k]) for k, _ in K)))
            if len(l) > 1:
                print("| **{} ort ± std** | {} |".format(g, " | ".join(ms([O[a][ek][k] for a in l]) for k, _ in K)))
    b = yukle_olcum("post_best")[2]; enk = (b[:, 2] >= T.BINA_KAPSAMA) & (b[:, 0] == 3)
    print("\n## Suzgecin sildigi enkaz binalari (toplam {} enkaz binasi)\n\n| model | suzgecsiz bulunan | suzgecli bulunan | suzgecin sildigi |\n|---|---|---|---|".format(enk.sum()))
    for a, o in O.items():
        print("| {} | {} | {} | {} |".format(a, o["suzgecsiz"]["tp"], o["suzgecli"]["tp"], o["silinen"]))
    print("\n## Sahne disi secimler (Microsoft)\n\n| model | secim sahnesi | secilen | Dice | P / R | bina P / R |\n|---|---|---|---|---|---|")
    for a, o in O.items():
        for k in o["suzgecli"]["secim"]:
            print("| {} | …{} | {} @{} | {} | {} / {} | {} / {} |".format(a, k["sahne"][-4:], k["v"], f(k["esik"], 2), f(k["dice"]), f(k["p"]), f(k["r"]), f(k["bp"]), f(k["br"])))
    for g, l in gruplar[:2]:
        v = [O[a]["suzgecli"]["sd"] for a in l if a in O]
        if len(v) == 3:
            print("\n**OLCUT {}: ortalama {} (>= 0,334?), en dusuk tohum {} (>= 0,25?) -> {}**".format(
                g, f(np.mean(v), 4), f(min(v), 4), "YETERLI" if np.mean(v) >= 0.334 and min(v) >= 0.25 else "YETERSIZ"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "olc":
        for ad in a[1:]:
            unet_olc(ad)
    else:
        {"maske": maske_yaz, "d1": d1_olc, "rapor": rapor}[a[0]]()
