"""Taze sinama: ilk 60 disindaki butun yol parcalari (docs/YOL_KAPATMA.md, Bolum 8). Model CALISMAZ, varsayilan kural degismez.

  LC_ALL=C python -m scripts.yol_taze sec        # 181 parca -> docs/yol_etiket/taze_secim.csv
  LC_ALL=C python -m scripts.yol_taze kesit      # iki bakis icin levhalar -> outputs/yol_kontrol/taze/ (git disi)
  LC_ALL=C python -m scripts.yol_taze birlestir  # taze_bakis1.csv + taze_bakis2.csv -> taze_etiket.csv
  LC_ALL=C python -m scripts.yol_taze sayfa      # Kuzey'in kor kontrolu -> outputs/yol_kontrol/yol_kontrol_2.html
  LC_ALL=C python -m scripts.yol_taze olc        # gecici karsilastirma -> logs/yol_taze.md + outputs/yol_kapatma_karsilastirma_2.png
  LC_ALL=C python -m scripts.yol_taze cevap <csv>  # Kuzey'in etiketleriyle HER SEY yeniden -> logs/yol_taze_kuzey.md
"""
import argparse
import base64
import csv
import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from dr import yol_kapatma as K
from scripts import yol_etiket as E
from scripts import yol_kontrol as C

ROOT = Path(__file__).resolve().parents[1]
ESKI_NO = 48                                   # ilk 60'tan; taze sinamaya karismaz
EN_AZ_YUZDE = 80                               # ek sart (docs/YOL_KAPATMA.md, 9.2)
SAYFA_N, DIGER_N, ACIK_N = 40, 12, 12          # en cok 40 resim; kapalilarin hepsi oncelikli
KARSILASTIR = ("S0", "S1-10", "S1-15", "S3", "S7")
ROTA = ("S0", "S1-15", "S7")
TOHUM, ILK_NO, KARO, SUTUN, SATIR = 0, 101, 520, 3, 2


def sec():
    """Numaralar 101'den baslar: ilk 60 ile karismaz."""
    eski = {(r["u"], r["v"], r["k"]) for r in E.oku("secim.csv")}
    S = [dict(q, grup=g) for g, x in E.adaylar().items() for q in x if (str(q["u"]), str(q["v"]), str(q["k"])) not in eski]
    random.Random(TOHUM).shuffle(S)
    with open(E.KLASOR / "taze_secim.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["no", "grup", "highway", "u", "v", "k", "bas_m", "son_m", "wkt"])
        w.writeheader()
        w.writerows({"no": ILK_NO + i, **q} for i, q in enumerate(S))
    print(len(S), "parca |", {g: sum(q["grup"] == g for q in S) for g in ("ana", "ara")})


def sira(bakis, satirlar):
    """Bakis 1: numara sirasi (zaten karisik). Bakis 2: baska karisik sira ve cevirme; -> [(kod, satir, ceyrek donus)]"""
    S = list(satirlar)
    if bakis == 1:
        return [(r["no"], r, 0) for r in S]
    rnd = random.Random(TOHUM + 2)
    rnd.shuffle(S)
    return [("K{:03d}".format(i + 1), r, rnd.choice((1, 2, 3))) for i, r in enumerate(S)]


def _karo(a):
    import cv2
    import numpy as np
    kod, r, don = a
    im = E.resim(r, numara=False)
    if im is None:
        im = np.zeros((KARO, KARO, 3), np.uint8)
    im = cv2.resize(np.rot90(im, don).copy(), (KARO, KARO), interpolation=cv2.INTER_AREA)
    for kal, renk in ((5, (0, 0, 0)), (2, (255, 255, 255))):
        cv2.putText(im, kod, (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, renk, kal, cv2.LINE_AA)
    im[[0, -1]] = im[:, [0, -1]] = 255
    return im


def kesit():
    import cv2
    import numpy as np
    out = E.CIKTI / "taze"
    out.mkdir(parents=True, exist_ok=True)
    S, n = E.oku("taze_secim.csv"), SUTUN * SATIR
    with ProcessPoolExecutor(6) as h:
        for b in (1, 2):
            L = sira(b, S)
            K = list(h.map(_karo, L))
            K += [np.zeros_like(K[0])] * (-len(K) % n)
            for i in range(0, len(K), n):
                lev = np.vstack([np.hstack(K[i + s * SUTUN:i + (s + 1) * SUTUN]) for s in range(SATIR)])
                cv2.imwrite(str(out / "b{}_{:02d}.jpg".format(b, i // n + 1)), lev[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])


def birlestir():
    """Iki bakis -> taze_etiket.csv. Ikinci bakis K kodlariyla yazilir, numaraya burada cevrilir. Fark = kararsiz."""
    from collections import Counter
    S = E.oku("taze_secim.csv")
    kod = {k: r["no"] for k, r, _ in sira(2, S)}
    A = {r["no"]: r["etiket"] for r in E.oku("taze_bakis1.csv")}
    B = {kod[r["kod"]]: r["etiket"] for r in E.oku("taze_bakis2.csv")}
    no = [r["no"] for r in S]
    if set(A) != set(no) or set(B) != set(no) or (set(A.values()) | set(B.values())) - set(E.ETIKETLER):
        raise SystemExit("iki bakis da butun parcalari gecerli etiketle icermeli")
    with open(E.KLASOR / "taze_etiket.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["no", "bakis1", "bakis2", "etiket"])
        w.writerows([n, A[n], B[n], E.son_etiket(A[n], B[n])] for n in no)
    print("uyum: {} / {}".format(sum(A[n] == B[n] for n in no), len(no)))
    print("farklar:", dict(Counter((A[n], B[n]) for n in no if A[n] != B[n])))
    print("son:", dict(Counter(E.son_etiket(A[n], B[n]) for n in no)))


def etiket_oku():
    return {int(r["no"]): r["etiket"] for r in E.oku("taze_etiket.csv")}


def liste(etiket, tohum=TOHUM):
    """Ikinci kontrol sayfasinin sirasi: kapalilar + acik 12 + parca 48; kalan yer kismen ve kararsiza (en cok 12, yari yari)."""
    rnd = random.Random(tohum)
    G = {e: sorted(n for n, x in etiket.items() if x == e) for e in E.ETIKETLER}
    kapali = G["kapali"] if len(G["kapali"]) < SAYFA_N else rnd.sample(G["kapali"], SAYFA_N - 1)
    acik = rnd.sample(G["acik"], min(ACIK_N, len(G["acik"]), SAYFA_N - 1 - len(kapali)))
    yer = min(DIGER_N, SAYFA_N - 1 - len(kapali) - len(acik))
    kismen = rnd.sample(G["kismen"], min(yer - yer // 2, len(G["kismen"])))
    out = kapali + acik + kismen + rnd.sample(G["kararsiz"], min(yer // 2, len(G["kararsiz"]))) + [ESKI_NO]
    rnd.shuffle(out)
    return out


TANIM = """<p>Açık mavi çizgi bir yol parçasıdır. Fotoğraf depremden sonra uydudan çekildi. Çizgiyi <b>baştan sona, iki ucu dahil</b> izleyin
ve <b>en kötü noktaya</b> göre karar verin.<br><b>Açık:</b> yolun hiçbir yerinde, kenarı dahil, moloz yok.
<b>Kısmen:</b> yolda az da olsa moloz var ama bir araç geçebilir. <b>Kapalı:</b> bir noktada moloz yolu kesiyor ya da araç geçecek yer yok;
çizgi molozun içinden geçiyor ya da içinde bitiyorsa da kapalıdır. Yandaki öbür yol, kaldırım ve boş arsa geçiş sayılmaz.
Göremiyorsanız tahmin etmeyin, "görünmüyor" deyin.</p>
"""


def sayfa_html(R):
    a, b = C.SAYFA.index("<p>Açık mavi"), C.SAYFA.index('<div class="g"><b id="n">')
    s = C.SAYFA[:a] + TANIM + C.SAYFA[b:]
    s = s.replace('"yol_kontrol"', '"yol_kontrol_2"').replace("yol_kontrol_cevap.csv", "yol_kontrol_2_cevap.csv")
    return s.replace("<title>Yol kontrolü</title>", "<title>Yol kontrolü 2</title>").replace("__RESIMLER__", json.dumps(R))


def _jpg(r):
    import cv2
    return base64.b64encode(cv2.imencode(".jpg", E.resim(r, numara=False)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])[1]).decode()


def sayfa():
    S = {int(r["no"]): r for r in E.oku("taze_secim.csv")}
    S[ESKI_NO] = next(r for r in E.oku("secim.csv") if int(r["no"]) == ESKI_NO)
    with ProcessPoolExecutor(6) as h:
        R = list(h.map(_jpg, [S[n] for n in liste(etiket_oku())]))
    yol = E.CIKTI / "yol_kontrol_2.html"
    yol.write_text(sayfa_html(R), encoding="utf-8")
    print(yol, len(R), "resim, {:.1f} MB".format(yol.stat().st_size / 1e6))


def ozet(durum, etiket):
    """durum: {no: "kapali" | "belirsiz" | ""} (kuralin dedigi); etiket: {no: etiket}. -> sayilar"""
    def n(e, d):
        return sum(durum[i] == d for i, x in etiket.items() if x == e)
    top = {e: sum(x == e for x in etiket.values()) for e in ("kapali", "kismen", "acik")}
    return {"kapali": top["kapali"], "kapali_kapatti": n("kapali", "kapali"), "kapali_belirsiz": n("kapali", "belirsiz"),
            "uyarisiz_kapali": n("kapali", ""), "kismen": top["kismen"], "kismen_kapatti": n("kismen", "kapali"),
            "kismen_belirsiz": n("kismen", "belirsiz"), "acik": top["acik"], "acik_kapatti": n("acik", "kapali"),
            "acik_belirsiz": n("acik", "belirsiz")}


def sart80(t):
    """9.2: "belirsiz" kapatmak sayilmaz; tam sayiyla karsilastirilir. Kapali yol yoksa sart tutmaz."""
    return t["kapali"] > 0 and 100 * t["kapali_kapatti"] >= EN_AZ_YUZDE * t["kapali"]


def belirsizlik(etiket, V, D, n=2000, tohum=TOHUM):
    """Kontrol edilmeyen etiketler: her yapay zeka sinifindaki kontrol sonucu o sinifin butununu temsil eder sayilir (agirlik = sinif / kontrol).
    Kontroller sinif icinde yeniden orneklenir; hepsi kontrol edilen sinif sabit kalir. -> {secenek: {olcu: (tahmin, alt, ust)}}, S7 secilme payi"""
    grup = {e: [i for i, x in etiket.items() if x == e] for e in E.ETIKETLER}
    kontrol = {e: [i for i in g if i in V] for e, g in grup.items()}

    def say(ornek):
        out = {}
        for s in ("S1-15", "S7"):
            t = dict.fromkeys(("kapali", "kapali_kapatti", "uyarisiz_kapali", "acik", "acik_kapatti"), 0.0)
            for e, L in ornek.items():
                for i in L:
                    w, k, r = len(grup[e]) / len(L), V[i], D[s][i]
                    if k in ("kapali", "acik"):
                        t[k] += w
                        t[k + "_kapatti"] += w * (r == "kapali")
                    t["uyarisiz_kapali"] += w * (k == "kapali" and r == "")
            out[s] = {**t, "kapali_oran": t["kapali_kapatti"] / t["kapali"] if t["kapali"] else 0.0,
                      "acik_oran": t["acik_kapatti"] / t["acik"] if t["acik"] else 0.0}
        return out
    nokta, rnd = say(kontrol), random.Random(tohum)
    B = [say({e: L if len(L) == len(grup[e]) else rnd.choices(L, k=len(L)) for e, L in kontrol.items() if L}) for _ in range(n)]
    ara = lambda s, m: (nokta[s][m], *(sorted(b[s][m] for b in B)[int(q * (n - 1))] for q in (0.025, 0.975)))
    return {s: {m: ara(s, m) for m in nokta[s]} for s in nokta}, sum(karar(b) == "S7" for b in B) / n


def karar(T):
    """Onceden sabitlenen secim kurali (docs/YOL_KAPATMA.md, 8.4) ve ek sart (9.2): S7 kapalilarin en az %80'ini KAPATMALI."""
    a, b = T["S7"], T["S1-15"]
    return "S7" if sart80(a) and a["uyarisiz_kapali"] <= b["uyarisiz_kapali"] and a["acik_kapatti"] < b["acik_kapatti"] else "S1-15"


def isle(etiket, cevap):
    """Kuzey'in cevaplari yapay zekanin etiketinin yerine gecer; "gorunmuyor" = kararsiz. -> (yeni etiketler, {no: cevap}, 48'in cevabi)"""
    L = liste(etiket)
    if set(cevap) != set(range(1, len(L) + 1)) or set(cevap.values()) - set(C.CEVAPLAR):
        raise SystemExit("CSV'de 1-{} arasi her resim icin bir cevap olmali: {}".format(len(L), ", ".join(C.CEVAPLAR)))
    V = {L[i - 1]: ("kararsiz" if c == "gorunmuyor" else c) for i, c in cevap.items()}
    eski = V.pop(ESKI_NO)
    return {**etiket, **V}, V, eski


def durumlar(G, br, engel):
    """-> {secenek: {no: kapali/belirsiz/""}}, 181 taze parca. S3'un gecikmesi uyari sayilmaz (rota programi onu belirsiz gostermez)."""
    from scripts import yol_kapatma as Y
    P = [(int(r["no"]), (int(r["u"]), int(r["v"]), int(r["k"])), float(r["bas_m"]), float(r["son_m"]), None) for r in E.oku("taze_secim.csv")]
    out = {}
    for s in KARSILASTIR:
        S = K.uygula(G, br, K.SECENEKLER[s], engel)
        yer = {(u, v, k): r for r in S for u, v, k, _ in r["yol"]["kenarlar"]}
        kapali = Y.etiket_karari(S, P)
        out[s] = {no: "kapali" if kapali[no] else "belirsiz" if yer[a]["belirsiz"] else "" for no, a, *_ in P}
    return out


def belirsizden_gecen(G, S, cift):
    """Acik rotalarin kacinda en az bir belirsiz yol var."""
    import networkx as nx

    from dr.routing import edge_cost
    H, B = K.grafa_yaz(G, S), {(u, v) for r in S if r["belirsiz"] for u, v, *_ in r["yol"]["kenarlar"]}
    n = 0
    for s, t in cift:
        try:
            yol = nx.shortest_path(H, s, t, weight=edge_cost)
        except nx.NetworkXNoPath:
            continue
        n += any(e in B for e in zip(yol[:-1], yol[1:]))
    return n


def tablo(T):
    out = ["| Seçenek | Kapalıyı kapattı | Kapalıya yalnız belirsiz dedi | Uyarısız kapalı | Kısmeni kapattı / belirsiz | Açığı yanlış kapattı | Açığa belirsiz dedi |",
           "|---|---|---|---|---|---|---|"]
    for s, t in T.items():
        out.append("| {} | {kapali_kapatti} / {kapali} | {kapali_belirsiz} | {uyarisiz_kapali} | {kismen_kapatti} / {kismen_belirsiz} ({kismen}) | {acik_kapatti} / {acik} | {acik_belirsiz} |".format(s, **t))
    return out


def hesapla(cevap=None):
    from dr import islahiye as I
    from dr.routing import load_graph
    from scripts import yol_kapatma as Y
    from scripts.model_rota_etkisi import ciftler
    etiket = etiket_oku()
    kim = "yapay zekâ (geçici)"
    out = ["# Taze sınama: 181 yol parçası\n", "Yöntem ve seçim kuralı ölçümden önce yazıldı (docs/YOL_KAPATMA.md, Bölüm 8). Betik: `scripts/yol_taze.py`.\n"]
    if cevap is not None:  # bos CSV de denetlenir (isle hata verir)
        yeni, V, eski = isle(etiket, cevap)
        kim = "Kuzey'in kontrolünden sonra"
        g = {n: c for n, c in V.items() if etiket[n] != "kararsiz" and c != "kararsiz"}
        out += ["## Uyum\n", "İkisinin de karar verdiği {} parçada uyum: {} / {}.\n".format(len(g), sum(etiket[n] == c for n, c in g.items()), len(g)),
                "| Yapay zekâ | Kuzey: açık | kısmen | kapalı | görünmüyor |", "|---|---|---|---|---|"]
        out += ["| {} | {} |".format(e, " | ".join(str(sum(etiket[n] == e and c == k for n, c in V.items())) for k in ("acik", "kismen", "kapali", "kararsiz")))
                for e in ("acik", "kismen", "kapali", "kararsiz")]
        E60, L60 = C.etiket_oku(), C.liste(C.etiket_oku())
        ilk = {L60[i - 1]: ("kararsiz" if c == "gorunmuyor" else c) for i, c in C.cevap_oku(E.KLASOR / "kuzey_cevap.csv").items()}
        kap = {s: v["kapatir"] for s, v in json.loads((ROOT / "logs/yol_kapatma_islahiye.json").read_text())["etiket"].items()}
        s60, T60 = C.oneri(kap, {**E60, **ilk, ESKI_NO: eski})
        out += ["", "## İlk 60: parça {} işlendi\n".format(ESKI_NO), "Yapay zekâ: {}, Kuzey: {}. İlk 60'ın seçim kuralı şimdi **{}** diyor.\n".format(E60[ESKI_NO], eski, s60),
                "| Seçenek | Kapalıyı yakalama | Açığı yanlış kapatma |", "|---|---|---|"]
        out += ["| {} | {} / {} | {} / {} |".format(s, *t) for s, t in T60.items()] + [""]
        etiket = yeni
    br, engel = I.bright(3)[0], I.binalar()
    D = durumlar(load_graph(*I.genis_kutu(), tarih=I.TARIH), br, engel)
    T = {s: ozet(d, etiket) for s, d in D.items()}
    say = {e: sum(x == e for x in etiket.values()) for e in E.ETIKETLER}
    out += ["## Etiketle karşılaştırma, {} (BRIGHT yıkık binalarıyla)\n".format(kim),
            "Etiketler: {acik} açık, {kismen} kısmen, {kapali} kapalı, {kararsiz} kararsız (karşılaştırmaya girmez).\n".format(**say),
            *tablo(T), "", "**Önceden yazılan kuralın seçtiği: {}**{}\n".format(karar(T), "" if cevap is not None else " (geçici; son karar Kuzey'in kontrolünden sonra)")]
    a = T["S7"]
    out += ["Ek şart (S7 kapalıların en az %80'ini kapatmalı): {} / {} = %{}, **{}**.\n".format(
        a["kapali_kapatti"], a["kapali"], Y.f(100 * a["kapali_kapatti"] / max(a["kapali"], 1)), "tuttu" if sart80(a) else "TUTMADI")]
    if cevap is not None:
        b, pay = belirsizlik(etiket_oku(), V, D)
        y = lambda x: "%{} (%{} – %{})".format(*(Y.f(100 * q, 0) for q in x))
        z = lambda x: "{} ({} – {})".format(*(Y.f(q, 0) for q in x))
        out += ["## Kontrol edilmeyen etiketlerin belirsizliği\n",
                "Kuzey {} parçayı kontrol etti, {} parçada etiket yalnız yapay zekânın. Aşağıda kontrol sonuçları kendi sınıflarının bütününe yayıldı (%95 aralık).\n".format(len(V), len(etiket) - len(V)),
                "| Seçenek | Tahmini kapalı yol | Kapattığı kapalı | Uyarısız kapalı | Açığı yanlış kapatma |", "|---|---|---|---|---|"]
        out += ["| {} | {} | {} | {} | {} |".format(s, z(t["kapali"]), y(t["kapali_oran"]), z(t["uyarisiz_kapali"]), y(t["acik_oran"])) for s, t in b.items()]
        out += ["", "Yeniden örneklemelerin %{} kadarında seçim kuralı S7 diyor.\n".format(Y.f(100 * pay, 0))]
    G = Y.graf(I.MERKEZ)
    kay = {"model": Y._kutuda(I.isaretler()["kapat"], I.MERKEZ), "bright": Y._kutuda(br, I.MERKEZ)}
    with ProcessPoolExecutor(6) as h:
        R = Y.olc("merkez", G, G, I.MERKEZ, kay, engel, ROTA, h)[0]
    out += ["## Rota sonuçları (yalnız rapor, seçimde kullanılmaz)\n",
            "İslahiye merkezi, 1 km × 1 km, 1000 çift, tohum 0. Etiketlerden bağımsızdır.\n",
            "| Bina kaynağı | Seçenek | Kapanan yol | Belirsiz yol | Açık rota | Belirsiz yoldan geçen açık rota | Ort. uzama | Adres erişimi |", "|---|---|---|---|---|---|---|---|"]
    cift, rota = ciftler(G), {}
    for k, x in R["kaynak"].items():
        for r in x["secenek"]:
            S = K.uygula(G, kay[k], K.SECENEKLER[r["ad"]], engel)
            r["belirsizden"] = belirsizden_gecen(G, S, cift) if any(q["belirsiz"] for q in S) else 0
            rota.setdefault(k, {})[r["ad"]] = r
            out.append("| {} | {} | {} / {} | {} | %{} | {} / {} | {} m | %{} |".format(
                {"model": "Model işaretleri", "bright": "BRIGHT gerçek yıkık"}[k], r["ad"], r["kapanan"], r["yol"], r["gecikmeli"], Y.f(100 * r["acik"]),
                r["belirsizden"], round(1000 * r["acik"]), Y.f(r["uzama_m"], 0), Y.f(100 * r["adres"])))
    ad = "yol_taze_kuzey" if cevap is not None else "yol_taze"
    (ROOT / "logs/{}.md".format(ad)).write_text("\n".join(out) + "\n")
    (ROOT / "logs/{}.json".format(ad)).write_text(json.dumps({"etiket": T, "karar": karar(T), "rota": rota, "durum": D}, ensure_ascii=False, indent=1))
    print("\n".join(out))
    sekil(G, kay["model"], rota["model"])


def sekil(G, P, rota):
    """S0, S1 (15 m), S7 yan yana; siyah-beyaz baskida okunur."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    from dr import islahiye as I
    from scripts.yol_kapatma import f
    x0, y0, x1, y1 = I.MERKEZ
    fig, ax = plt.subplots(1, 3, figsize=(18, 7))
    for a, (s, ad) in zip(ax, (("S0", "S0: bugünkü kural, 25 m"), ("S1-15", "S1: 15 m"), ("S7", "S7: genişlik + 15 m belirsiz"))):
        for r in K.uygula(G, P, K.SECENEKLER[s]):
            stil = dict(color="black", lw=3.4, zorder=4) if r["kapali"] else dict(color="black", lw=1.8, ls=(0, (2, 1.4)), zorder=3) if r["belirsiz"] else dict(color="0.74", lw=1.1, zorder=2)
            a.plot(*r["yol"]["cizgi"].xy, **stil)
        for p in P:
            a.fill(*p.exterior.xy, facecolor="white", edgecolor="black", hatch="/////", lw=0.8, zorder=5)
        t = rota[s]
        a.set_title("{}\n{} yol kapalı, {} belirsiz, açık rota %{}".format(ad, t["kapanan"], t["gecikmeli"], f(100 * t["acik"])), fontsize=13)
        a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([])
        a.set_xlim(x0 - 30, x1 + 30); a.set_ylim(y0 - 30, y1 + 30)
        a.plot([x0, x0 + 200], [y0 - 12] * 2, color="black", lw=2)
        a.text(x0 + 210, y0 - 18, "200 m", fontsize=10)
    fig.legend(handles=[Line2D([], [], color="black", lw=3.4, label="Kapatılan yol"), Line2D([], [], color="black", lw=1.8, ls=(0, (2, 1.4)), label="Belirsiz yol (+50 m)"),
                        Line2D([], [], color="0.74", lw=1.1, label="Açık sayılan yol"), Patch(facecolor="white", edgecolor="black", hatch="/////", label="Modelin yıkık dediği bina")],
               loc="lower center", ncol=4, frameon=False, fontsize=11)
    fig.text(0.5, 0.955, "İslahiye merkezi, 1 km × 1 km, 5 Şubat 2023 yol ağı (© OpenStreetMap katkıcıları)", ha="center", fontsize=11)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.07, wspace=0.03)
    fig.savefig(ROOT / "outputs/yol_kapatma_karsilastirma_2.png", dpi=150)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("is_", choices=("sec", "kesit", "birlestir", "sayfa", "olc", "cevap"))
    p.add_argument("csv", nargs="?")
    a = p.parse_args(argv)
    if (a.is_ == "cevap") != bool(a.csv):
        p.error("CSV dosyasi yalniz cevap icin verilir")
    import pyproj  # noqa: F401
    if a.is_ == "cevap":
        return hesapla(C.cevap_oku(a.csv))
    {"sec": sec, "kesit": kesit, "birlestir": birlestir, "sayfa": sayfa, "olc": hesapla}[a.is_]()


if __name__ == "__main__":
    main()
