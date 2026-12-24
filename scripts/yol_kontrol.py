"""Kuzey'in kor kontrolu: en cok 25 yol resmi ve cevap CSV'sinin degerlendirilmesi (docs/YOL_KAPATMA.md, Bolum 7).

  LC_ALL=C python -m scripts.yol_kontrol sayfa             # -> outputs/yol_kontrol/yol_kontrol.html (internetsiz acilir)
  LC_ALL=C python -m scripts.yol_kontrol cevap <csv>       # uyum, yeni etiketler, oneri degisiyor mu
Resim numaralari karisiktir (tohum 0); hangisinin kararsiz oldugu, yapay zekanin karari ve kurallarin dedigi sayfada YOKTUR.
"""
import argparse
import base64
import csv
import json
import random
from pathlib import Path

from dr.yol_kapatma import SECENEKLER
from scripts import yol_etiket as E

ROOT = Path(__file__).resolve().parents[1]
EN_COK_KARARSIZ, EMIN_N, TOHUM = 15, 10, 0
CEVAPLAR = ("acik", "kismen", "kapali", "gorunmuyor")
DISI = {"S5", "S6", "B5", "S7"}  # ilk secime girmez: S5, S6 karari degistirmez; S7 ilk 60 goruldukten sonra cikti


def liste(etiket, tohum=TOHUM):
    """etiket: {no: etiket} -> karisik sirada secilen no'lar (sayfadaki 1, 2, 3...)."""
    rnd = random.Random(tohum)
    kararsiz = sorted(n for n, e in etiket.items() if e == "kararsiz")
    emin = sorted(n for n, e in etiket.items() if e != "kararsiz")
    if len(kararsiz) > EN_COK_KARARSIZ:
        raise SystemExit("15'ten cok kararsiz var: secimi en cok etkileyenler ayrilmali")
    out = kararsiz + rnd.sample(emin, min(EMIN_N, len(emin)))
    rnd.shuffle(out)
    return out


def oneri(kapatir, etiket):
    """Olcumden once sabitlenen secim kurali (docs/YOL_KAPATMA.md, Bolum 3). -> (secenek, tablo)
    kapatir: {secenek: kapatilan no'lar}; etiket: {no: etiket}. Tablo: {secenek: (kapali yakalanan, kapali, yanlis, acik)}"""
    kapali = {n for n, e in etiket.items() if e == "kapali"}
    acik = {n for n, e in etiket.items() if e == "acik"}
    T = {s: (len(kapali & set(k)), len(kapali), len(acik & set(k)), len(acik)) for s, k in kapatir.items() if s in SECENEKLER and s not in DISI}

    def sira(s):
        k = SECENEKLER[s]
        return T[s][2], not k.genislik, k.cephe + k.genislik + k.kose + (k.R != 25), s
    return min((s for s in T if T[s][0] >= T["S0"][0]), key=sira), T


def etiket_oku():
    return {int(r["no"]): r["etiket"] for r in E.oku("etiket.csv")}


def degerlendir(cevap, etiket, kapatir):
    """cevap: {resim no (1..): cevap}. -> rapor satirlari"""
    L = liste(etiket)
    if set(cevap) != set(range(1, len(L) + 1)) or set(cevap.values()) - set(CEVAPLAR):
        raise SystemExit("CSV'de 1-{} arasi her resim icin bir cevap olmali: {}".format(len(L), ", ".join(CEVAPLAR)))
    C = {L[i - 1]: ("kararsiz" if c == "gorunmuyor" else c) for i, c in cevap.items()}
    emin = {n: c for n, c in C.items() if etiket[n] != "kararsiz"}
    eklenen = {n: c for n, c in C.items() if etiket[n] == "kararsiz" and c != "kararsiz"}
    ayni = sum(etiket[n] == c for n, c in emin.items())
    out = ["Uyum (yapay zekanin emin oldugu {} ornek): {} / {}".format(len(emin), ayni, len(emin))]
    out += ["  parca {}: yapay zeka {}, Kuzey {}".format(n, etiket[n], c) for n, c in sorted(emin.items()) if etiket[n] != c]
    out.append("Kararsizlardan etiket alan: {} / {}  {}".format(
        len(eklenen), sum(etiket[n] == "kararsiz" for n in L), dict(sorted(eklenen.items()))))
    durum = {"once (yalniz yapay zeka)": etiket, "kararsizlar eklendi": {**etiket, **eklenen},
             "kararsizlar + farkli olanda Kuzey'in cevabi": {**etiket, **C}}
    ilk = oneri(kapatir, etiket)[0]
    for ad, e in durum.items():
        s, T = oneri(kapatir, e)
        out += ["", "{}: ONERI {}{}".format(ad, s, "" if s == ilk else "  <-- DEGISTI (once {})".format(ilk)),
                "  secenek  kapaliyi yakalama  acigi yanlis kapatma"]
        out += ["  {:8} {:>3} / {:<3}          {:>3} / {}".format(k, *v) for k, v in T.items()]
    return out


def cevap_oku(yol):
    with open(yol, newline="", encoding="utf-8-sig") as f:
        satir = list(csv.DictReader(f))
    if len({r["resim"] for r in satir}) != len(satir):
        raise SystemExit("ayni resim iki kez yazilmis")
    return {int(r["resim"]): r["cevap"].strip() for r in satir}


SAYFA = """<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Yol kontrolü</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
body{font:18px/1.45 system-ui,sans-serif;margin:0;background:#f4f4f2;color:#1c1c1c}main{max-width:920px;margin:0 auto;padding:16px}
img{width:100%;max-height:58vh;object-fit:contain;background:#000;display:block}
.d{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:12px 0}
button{font:inherit;padding:14px 6px;border:2px solid #555;background:#fff;border-radius:6px;cursor:pointer}
button[aria-pressed=true]{background:#1c1c1c;color:#fff}button:focus-visible{outline:3px solid #2a6fdb}
button:disabled{opacity:.4;cursor:default}.g{display:flex;gap:8px;justify-content:space-between;align-items:center}
@media(max-width:560px){.d{grid-template-columns:1fr 1fr}}</style></head><body><main>
<p>Açık mavi çizgi bir yol parçasıdır. Fotoğraf depremden sonra uydudan çekildi. <b>Çizginin üstündeki yola</b> bakın.
Açık: yolda enkaz yok. Kısmen: enkaz yola taşmış, geçecek yer kalmış. Kapalı: enkaz yolu boydan boya kesiyor.
Göremiyorsanız tahmin etmeyin, "görünmüyor" deyin.</p>
<div class="g"><b id="n"></b><span id="k"></span></div><img id="r" alt="Yol parçasının uydu fotoğrafı">
<div class="d" id="d"></div><div class="g"><button id="geri">← Önceki</button><button id="indir" disabled>CSV indir</button>
<button id="ileri">Sonraki →</button></div><p id="m" role="status"></p></main><script>
const R=__RESIMLER__,AD=[["acik","Açık"],["kismen","Kısmen"],["kapali","Kapalı"],["gorunmuyor","Görünmüyor"]];
const $=x=>document.getElementById(x);let C={},i=0;
try{C=JSON.parse(localStorage.getItem("yol_kontrol")||"{}")}catch(e){}
function sakla(){try{localStorage.setItem("yol_kontrol",JSON.stringify(C))}catch(e){}}
function ciz(){$("r").src="data:image/jpeg;base64,"+R[i];$("n").textContent="Resim "+(i+1)+" / "+R.length;
const s=Object.keys(C).length;$("k").textContent=s+" cevap verildi";$("geri").disabled=i===0;$("ileri").disabled=i===R.length-1;
$("indir").disabled=s<R.length;$("m").textContent=s<R.length?"Bütün resimler bitince CSV indirilebilir.":"Bitti. CSV indirin.";
$("d").replaceChildren(...AD.map(([k,a])=>{const b=document.createElement("button");b.textContent=a;b.dataset.c=k;
b.setAttribute("aria-pressed",C[i+1]===k);b.onclick=()=>{C[i+1]=k;sakla();if(i<R.length-1)i++;ciz()};return b}))}
$("geri").onclick=()=>{i--;ciz()};$("ileri").onclick=()=>{i++;ciz()};
$("indir").onclick=()=>{const t="resim,cevap\\n"+R.map((_,j)=>(j+1)+","+C[j+1]).join("\\n")+"\\n";
const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([t],{type:"text/csv"}));a.download="yol_kontrol_cevap.csv";a.click()};
ciz();</script></body></html>
"""


def sayfa():
    import cv2
    satir = {int(r["no"]): r for r in E.oku("secim.csv")}
    R = []
    for n in liste(etiket_oku()):
        ok, b = cv2.imencode(".jpg", E.resim(satir[n], numara=False)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        R.append(base64.b64encode(b).decode())
    yol = E.CIKTI / "yol_kontrol.html"
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(SAYFA.replace("__RESIMLER__", json.dumps(R)), encoding="utf-8")
    print(yol, len(R), "resim, {:.1f} MB".format(yol.stat().st_size / 1e6))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("is_", choices=("sayfa", "cevap"))
    p.add_argument("csv", nargs="?")
    a = p.parse_args(argv)
    if a.is_ == "sayfa":
        import pyproj  # noqa: F401
        return sayfa()
    if not a.csv:
        p.error("cevap icin CSV dosyasi gerekli")
    K = {s: v["kapatir"] for s, v in json.loads((ROOT / "logs/yol_kapatma_islahiye.json").read_text())["etiket"].items()}
    print("\n".join(degerlendir(cevap_oku(a.csv), etiket_oku(), K)))


if __name__ == "__main__":
    main()
