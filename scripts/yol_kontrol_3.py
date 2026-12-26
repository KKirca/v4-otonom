"""S7'nin kapattigi yollarin iki kisiyle kor kontrolu (docs/YOL_KONTROL_3.md). Model ve kural CALISMAZ.

  LC_ALL=C python -m scripts.yol_kontrol_3 sayfa                      # -> outputs/yol_kontrol/yol_kontrol_3.html (internetsiz acilir)
  LC_ALL=C python -m scripts.yol_kontrol_3 cevap <kuzey.csv> <yusuf.csv>  # iki kisi de bitince -> logs/yol_kontrol_3.md
Sayfada yol numarasi, eski etiket ve kuralin karari YOKTUR. Betik de hangi resmin hangi yol oldugunu ekrana yazmaz.
"""
import argparse
import json
import math
import random
from pathlib import Path

from scripts import yol_etiket as E
from scripts import yol_kontrol as C
from scripts import yol_taze as T

ROOT = Path(__file__).resolve().parents[1]
YOLLAR = (105, 112, 152, 153, 163, 166, 180, 196, 202, 209, 214, 219, 224, 226, 228, 231, 241, 250, 257, 262, 265, 266, 268, 101, 106, 131, 134, 141,
          149, 167, 183, 186, 191, 197, 207, 208, 215, 223, 245, 251, 253, 254, 261, 271, 276, 117, 128, 135, 170, 171, 203, 213, 230, 236, 263, 275)
KONTROL_N, TOHUM = 14, 3
KISILER = ("kuzey", "yusuf")
Z = 1.959964


def s7_kapatti():
    """181 taze parcadan S7'nin kapattiklari (kayitli karar, logs/yol_taze.json)."""
    d = json.loads((ROOT / "logs/yol_taze.json").read_text())["durum"]["S7"]
    return {int(n) for n in d if d[n] == "kapali"}, {int(n) for n in d}


def onceki():
    """Kuzey'in ikinci kontroldeki cevaplari (24 Aralik): {parca no: etiket}"""
    return T.isle(T.etiket_oku(), C.cevap_oku(E.KLASOR / "kuzey_cevap_2.csv"))[1]


def liste():
    """-> (karisik sirada parca no'lari, kontrol yollari)"""
    kapali, hepsi = s7_kapatti()
    rnd = random.Random(TOHUM)
    kontrol = rnd.sample(sorted(hepsi - kapali - set(onceki())), KONTROL_N)
    L = list(YOLLAR) + kontrol
    rnd.shuffle(L)
    return L, set(kontrol)


def _yerine(s, eski, yeni):
    if s.count(eski) != 1:
        raise SystemExit("sayfa kalibi degismis: " + eski[:40])
    return s.replace(eski, yeni)


def sayfa_html(R):
    """yol_taze'nin sayfasi (ayni TANIM, ayni dort cevap) + basta kisi secimi; cevaplar kisiye gore ayri saklanir."""
    s = T.sayfa_html(R)
    s = _yerine(s, "<title>Yol kontrolü 2</title>", "<title>Yol kontrolü 3</title>")
    s = _yerine(s, '<div class="g"><b id="n">', '<div id="kim"><p><b>Siz kimsiniz?</b></p><div class="g"><button data-k="kuzey">Kuzey</button>'
                '<button data-k="yusuf">Yusuf</button></div></div><div id="is" hidden><p id="ad"></p><div class="g"><b id="n">')
    s = _yerine(s, '<p id="m" role="status"></p>', '<p id="m" role="status"></p></div>')
    s = _yerine(s, 'let C={},i=0;\ntry{C=JSON.parse(localStorage.getItem("yol_kontrol_2")||"{}")}catch(e){}',
                'let C={},i=0,K="";\nfunction basla(k,a){K=k;C={};try{C=JSON.parse(localStorage.getItem("yol_kontrol_3_"+K)||"{}")}catch(e){}\n'
                'i=0;while(i<R.length-1&&C[i+1])i++;$("ad").textContent="Cevaplayan: "+a+". Yarıda bırakırsanız cevaplar bu tarayıcıda kalır.";'
                '$("kim").hidden=true;$("is").hidden=false;ciz()}\n'
                'document.querySelectorAll("[data-k]").forEach(b=>b.onclick=()=>basla(b.dataset.k,b.textContent));')
    s = _yerine(s, 'localStorage.setItem("yol_kontrol_2",', 'localStorage.setItem("yol_kontrol_3_"+K,')
    s = _yerine(s, '"resim,cevap\\n"+R.map((_,j)=>(j+1)+","+C[j+1])', '"resim,cevap,kisi\\n"+R.map((_,j)=>(j+1)+","+C[j+1]+","+K)')
    s = _yerine(s, '"yol_kontrol_2_cevap.csv"', '"yol_kontrol_3_"+K+".csv"')
    return _yerine(s, "\nciz();</script>", "</script>")


def sayfa():
    from concurrent.futures import ProcessPoolExecutor
    S = {int(r["no"]): r for r in E.oku("taze_secim.csv")}
    with ProcessPoolExecutor(6) as h:
        R = list(h.map(T._jpg, [S[n] for n in liste()[0]]))
    yol = E.CIKTI / "yol_kontrol_3.html"
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(sayfa_html(R), encoding="utf-8")
    print(yol, len(R), "resim, {:.1f} MB".format(yol.stat().st_size / 1e6))


# --- hesap (docs/YOL_KONTROL_3.md, cevaplardan once yazildi) -------------------------------------------------------------
def oku(yol, kisi, n):
    """CSV -> {resim no: cevap}. Eksik, fazla, gecersiz ya da baska kisinin dosyasi hata verir."""
    import csv
    c = C.cevap_oku(yol)
    if set(c) != set(range(1, n + 1)) or set(c.values()) - set(C.CEVAPLAR):
        raise SystemExit("{}: 1-{} arasi her resim icin gecerli bir cevap olmali; kisi bitirmeden oran hesaplanmaz".format(yol, n))
    with open(yol, newline="", encoding="utf-8-sig") as f:
        if {r.get("kisi") for r in csv.DictReader(f)} != {kisi}:
            raise SystemExit("{}: bu dosya {} adiyla doldurulmamis".format(yol, kisi))
    return c


def wilson(k, n):
    """-> (oran, alt, ust), %95 Wilson araligi; n = 0 ise None"""
    if not n:
        return None
    p, d = k / n, 1 + Z * Z / n
    m, y = p + Z * Z / (2 * n), Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    return p, max(0.0, (m - y) / d), min(1.0, (m + y) / d)


def oranlar(cevaplar):
    """-> {ad: (pay, payda, wilson)} ve sayilar. "gorunmuyor" (kararsiz) hicbir oranda yok."""
    s = {k: sum(c == k for c in cevaplar) for k in C.CEVAPLAR}
    kap, kis, ac = s["kapali"], s["kismen"], s["acik"]
    T_ = {"kısmen hariç": (kap, kap + ac), "kısmen açık sayılınca": (kap, kap + kis + ac), "kısmen kapalı sayılınca": (kap + kis, kap + kis + ac)}
    return {a: (k, n, wilson(k, n)) for a, (k, n) in T_.items()}, s


def uyum(a, b):
    """Iki cevap listesi -> (ayni, toplam, Cohen kappa ya da None)"""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n if n else 0.0
    pe = sum(a.count(k) * b.count(k) for k in C.CEVAPLAR) / n ** 2 if n else 1.0
    return sum(x == y for x, y in zip(a, b)), n, (po - pe) / (1 - pe) if pe < 1 else None


def rapor(cevap):
    """cevap: {"kuzey": {resim: cevap}, "yusuf": {...}} -> satirlar"""
    if set(cevap) != set(KISILER):
        raise SystemExit("iki kisinin de cevabi gerekli")
    L, kontrol = liste()
    kapali = s7_kapatti()[0]
    eski = {n: ("gorunmuyor" if c == "kararsiz" else c) for n, c in onceki().items() if n in kapali}
    if set(YOLLAR) | set(eski) != kapali or set(YOLLAR) & set(eski):
        raise SystemExit("56 yol + onceki kontrol, S7'nin kapattigi yollara esit degil")
    f = lambda w: "hesaplanamaz" if w is None else "%{:.1f} (%{:.1f} – %{:.1f})".format(*(100 * x for x in w)).replace(".", ",")
    P = {k: {L[i - 1]: c for i, c in v.items()} for k, v in cevap.items()}
    out = ["# Yol kontrolü 3: S7'nin kapattığı yollar\n", "Yöntem cevaplardan önce yazıldı: `docs/YOL_KONTROL_3.md`.\n",
           "## S7'nin kapattığı {} yol ({} yeni + {} önceki)\n".format(len(kapali), len(YOLLAR), len(eski)),
           "| Kim | Kapalı | Kısmen | Açık | Görünmüyor | Oran | Pay / payda | Sonuç (%95) |", "|---|---|---|---|---|---|---|---|"]
    for k in KISILER:
        T_, s = oranlar([P[k][n] for n in YOLLAR] + list(eski.values()))
        out += ["| {} | {kapali} | {kismen} | {acik} | {gorunmuyor} | {} | {} / {} | {} |".format(k.capitalize(), a, x, n, f(w), **s) for a, (x, n, w) in T_.items()]
    out += ["", "Önceki {} yolun cevabı iki satırda da Kuzey'indir (24 Aralık).\n".format(len(eski)), "## Yalnız 56 yeni yol\n",
            "| Kim | Kapalı | Kısmen | Açık | Görünmüyor |", "|---|---|---|---|---|"]
    sat = lambda k, N: "| {} | {kapali} | {kismen} | {acik} | {gorunmuyor} |".format(k.capitalize(), **oranlar([P[k][n] for n in N])[1])
    out += [sat(k, YOLLAR) for k in KISILER]
    out += ["", "## Kontrol yolları (S7 kapatmadı; yukarıdaki oranlara girmez)\n", "| Kim | Kapalı | Kısmen | Açık | Görünmüyor |", "|---|---|---|---|---|"]
    out += [sat(k, sorted(kontrol)) for k in KISILER]
    out += ["", "## İki kişinin uyumu\n", "| Yollar | Aynı cevap | Yüzde | Kappa |", "|---|---|---|---|"]
    ikisi = [n for n in L if "gorunmuyor" not in (P["kuzey"][n], P["yusuf"][n])]
    for ad, N in (("{} resmin hepsi".format(len(L)), L), ("56 yeni yol", YOLLAR), ("ikisinin de gördüğü yollar", ikisi)):
        a, n, kp = uyum(*([P[k][q] for q in N] for k in KISILER))
        out.append("| {} | {} / {} | {} | {} |".format(ad, a, n, "%{:.1f}".format(100 * a / n).replace(".", ",") if n else "–", "hesaplanamaz" if kp is None else "{:.2f}".format(kp).replace(".", ",")))
    fark = [(n, P["kuzey"][n], P["yusuf"][n]) for n in sorted(L) if P["kuzey"][n] != P["yusuf"][n]]
    out += ["", "## Farklı cevaplar (ortalaması alınmaz)\n", "| Parça | Kuzey | Yusuf |", "|---|---|---|"] + ["| {} | {} | {} |".format(*x) for x in fark]
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = p.add_subparsers(dest="is_", required=True)
    alt.add_parser("sayfa")
    c = alt.add_parser("cevap")
    c.add_argument("kuzey"); c.add_argument("yusuf")
    a = p.parse_args(argv)
    if a.is_ == "sayfa":
        import pyproj  # noqa: F401
        return sayfa()
    n = len(liste()[0])
    out = rapor({k: oku(getattr(a, k), k, n) for k in KISILER})      # ikisi de okunmadan hicbir sey yazilmaz
    (ROOT / "logs/yol_kontrol_3.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
