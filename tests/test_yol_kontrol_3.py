"""Iki kisilik kor kontrol (scripts/yol_kontrol_3.py): sayfa hicbir sey sizdirmaz; oranlar yalniz iki kisi de bitince hesaplanir."""
import html
import json
import re
import shutil
import subprocess

import pytest

pytest.importorskip("shapely")
from scripts import yol_kontrol as C
from scripts import yol_kontrol_3 as Y
from scripts import yol_taze as T

CHROME = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)


def test_yollar_s7nin_kapattiklari_eksi_kuzeyin_baktiklari():
    kapali, hepsi = Y.s7_kapatti()
    assert len(Y.YOLLAR) == len(set(Y.YOLLAR)) == 56 and len(kapali) == 81
    assert set(Y.YOLLAR) == kapali - set(Y.onceki()) and len(kapali & set(Y.onceki())) == 25
    L, kontrol = Y.liste()
    assert len(L) == len(set(L)) == 70 and (L, kontrol) == Y.liste() and len(kontrol) == 14
    assert not kontrol & kapali and not kontrol & set(Y.onceki()) and kontrol <= hepsi
    assert L[:56] != list(Y.YOLLAR) and kontrol & set(L[:35]) and kontrol & set(L[35:])


def test_sayfa_kor_internetsiz_ayni_tanim():
    s = Y.sayfa_html(["QUJD"] * 3)
    assert T.TANIM in s and str(C.CEVAPLAR[0]) in s
    assert re.findall(r'\["(\w+)","(\w[^"]*)"\]', s) == [("acik", "Açık"), ("kismen", "Kısmen"), ("kapali", "Kapalı"), ("gorunmuyor", "Görünmüyor")]
    assert not re.search(r"https?://|parça \d|yapay|S7|kararsiz|taze|kontrol yolu|yol_kontrol_2|__RESIMLER__", s)
    assert not re.search(r"\b({})\b".format("|".join(map(str, Y.liste()[0]))), s)


@pytest.mark.skipif(CHROME is None, reason="Chrome yok")
def test_sayfa_iki_kisi_ayri_saklanir(tmp_path):
    s = Y.sayfa_html(["QUJD"] * 3).replace("</body>", """<pre id="cikti">CALISMADI</pre><script>(async()=>{let o={};try{
      let ad=[],metin=[];URL.createObjectURL=b=>{metin.push(b.text());return "#"};HTMLAnchorElement.prototype.click=function(){ad.push(this.download)};
      const bas=(q)=>document.querySelector(q).click(), dugme=k=>bas('[data-k='+k+']'), cevap=c=>bas('[data-c='+c+']');
      o.once=$("is").hidden; dugme("kuzey"); o.kilit=$("indir").disabled; cevap("acik");cevap("kapali");
      dugme("yusuf"); o.yusuf_bos=$("k").textContent; cevap("kismen");cevap("kismen");cevap("gorunmuyor");$("indir").click();
      dugme("kuzey"); o.kuzey_kaldi=$("n").textContent; cevap("kapali");$("indir").click();
      o.ad=ad;o.metin=await Promise.all(metin);o.anahtar=Object.keys(localStorage).sort();localStorage.clear()}catch(e){o={hata:String(e)}}
      document.getElementById("cikti").textContent=JSON.stringify(o)})()</script></body>""")
    f = tmp_path / "s.html"; f.write_text(s, encoding="utf-8")
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=%s" % (tmp_path / "p"), "--virtual-time-budget=3000",
                        "--dump-dom", f.as_uri()], capture_output=True, text=True, timeout=60)
    o = json.loads(html.unescape(re.search(r'<pre id="cikti">(.*?)</pre>', r.stdout, re.S).group(1)))
    assert "hata" not in o, o
    assert o["once"] and o["kilit"] and o["yusuf_bos"] == "0 cevap verildi" and o["kuzey_kaldi"] == "Resim 3 / 3"
    assert o["ad"] == ["yol_kontrol_3_yusuf.csv", "yol_kontrol_3_kuzey.csv"] and o["anahtar"] == ["yol_kontrol_3_kuzey", "yol_kontrol_3_yusuf"]
    assert o["metin"] == ["resim,cevap,kisi\n1,kismen,yusuf\n2,kismen,yusuf\n3,gorunmuyor,yusuf\n", "resim,cevap,kisi\n1,acik,kuzey\n2,kapali,kuzey\n3,kapali,kuzey\n"]


def test_oran_aralik_uyum():
    o, s = Y.oranlar(["kapali"] * 6 + ["kismen"] * 2 + ["acik"] * 2 + ["gorunmuyor"] * 3)
    assert s["gorunmuyor"] == 3 and [v[:2] for v in o.values()] == [(6, 8), (6, 10), (8, 10)]
    p, a, u = Y.wilson(8, 10)
    assert p == 0.8 and a == pytest.approx(0.4902, abs=1e-4) and u == pytest.approx(0.9433, abs=1e-4)      # bilinen Wilson degeri
    assert Y.wilson(0, 0) is None and Y.wilson(0, 5)[1] == 0 and Y.wilson(5, 5)[2] == 1
    a = ["kapali"] * 25 + ["acik"] * 25
    b = ["kapali"] * 20 + ["acik"] * 5 + ["kapali"] * 10 + ["acik"] * 15
    n, t, k = Y.uyum(a, b)
    assert (n, t) == (35, 50) and k == pytest.approx(0.4)
    assert Y.uyum(["acik"] * 3, ["acik"] * 3) == (3, 3, None)


def yaz(yol, kisi, c):
    yol.write_text("resim,cevap,kisi\n" + "".join("{},{},{}\n".format(i, x, kisi) for i, x in c.items()))
    return str(yol)


def test_iki_kisi_bitmeden_oran_yok(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(Y, "ROOT", tmp_path)
    tam = {i: "kapali" for i in range(1, 71)}
    k = yaz(tmp_path / "k.csv", "kuzey", tam)
    yarim = yaz(tmp_path / "y.csv", "yusuf", {i: "acik" for i in range(1, 70)})
    for arg in ([k], [k, yarim], [k, k], [k, str(tmp_path / "yok.csv")]):
        with pytest.raises((SystemExit, FileNotFoundError)):
            Y.main(["cevap", *arg])
    assert "%" not in capsys.readouterr().out and not (tmp_path / "logs").exists()
    with pytest.raises(SystemExit):
        Y.rapor({"kuzey": tam})


def test_kontrol_yollari_orana_girmez():
    L, kontrol = Y.liste()
    eski = [c for n, c in Y.onceki().items() if n in Y.s7_kapatti()[0]]
    A = {i + 1: "acik" if n in kontrol else "kapali" for i, n in enumerate(L)}
    s = "\n".join(Y.rapor({"kuzey": A, "yusuf": {**A, 1: "gorunmuyor"}}))
    n = 56 + eski.count("kapali")
    assert "| Kuzey | {} | {} | {} | {} | kısmen hariç | {} / {} |".format(n, eski.count("kismen"), eski.count("acik"), eski.count("kararsiz"), n, n + eski.count("acik")) in s
    assert "| Kuzey | 0 | 0 | 14 | 0 |" in s and "| 70 resmin hepsi | 69 / 70 | %98,6 |" in s
