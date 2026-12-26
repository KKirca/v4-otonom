"""Asama 15: panel. Sunucu yalniz 127.0.0.1'de; sayfa disaridan hicbir sey istemez; uc ornek kayit sonuna kadar oynar."""
import json
import os
import re
import threading
import urllib.request
import pytest
from beyin.haritalar import KOK

ORNEK = ("gecis", "kapali", "maras")


@pytest.fixture(scope="module")
def adres():
    from panel.sunucu import sunucu
    s = sunucu(0)
    assert s.server_address[0] == "127.0.0.1"
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % s.server_address[1]
    s.shutdown()


def al(u):
    return urllib.request.urlopen(u, timeout=10).read().decode("utf-8")


def test_sayfa_acilir_ve_disari_cikmaz(adres):
    h = al(adres + "/")
    assert "Afet kamyonu" in h and not re.search(r"https?://|//cdn|@import|url\(", h)
    assert {q[0] for q in json.loads(al(adres + "/liste"))} >= set(ORNEK)


def test_disaridaki_dosya_verilmez(adres):
    for y in ("/kayit/..%2F..%2FDURUM", "/video/..%2Fpy.mp4", "/../DURUM.md"):
        with pytest.raises(urllib.error.HTTPError):
            al(adres + y)


@pytest.mark.parametrize("ad", ORNEK)
def test_kayit_tam(adres, ad):
    d = json.loads(al(adres + "/kayit/" + ad))
    t = [k[0] for k in d["kareler"]]
    assert t == sorted(t) and len(t) > 100 and d["olaylar"][-1][2] == "BITTI" and abs(t[-1] - d["olaylar"][-1][0]) < 3
    assert all(k[7] and k[8] and k[9] in ("iyi", "uyari", "kotu", "bilgi") for k in d["kareler"]) and all(0 <= k[5] < len(d["rotalar"]) for k in d["kareler"])
    x, y = d["kareler"][-1][1:3]
    assert ((x - d["B"][0]) ** 2 + (y - d["B"][1]) ** 2) ** 0.5 < 6


def test_uc_kayit_sonuna_kadar_oynar():
    """Sayfanin kendi kodu, sahte bir tarayici govdesiyle (quickjs) calisir; her kayit 12x hizda sonuna kadar oynatilir."""
    import quickjs
    h = open(os.path.join(KOK, "panel", "index.html"), encoding="utf-8").read()
    js = h[h.index("<script>") + 8:h.index("</script>")]
    kab = r"""
var E={};var ctx=new Proxy({},{get:(o,k)=>k in o?o[k]:()=>({}),set:(o,k,v)=>{o[k]=v;return true}});
var el=i=>E[i]||(E[i]={id:i,style:{},dataset:{},children:[],textContent:"",innerHTML:"",value:"",hidden:false,className:"",currentTime:0,width:900,height:700,append(...a){this.children.push(...a)},setAttribute(){},getContext:()=>ctx,getBoundingClientRect:()=>({width:900,height:700})});
var cagir=null,simdi=0;var document={getElementById:el,createElement:()=>el("e"+Math.random()),querySelectorAll:()=>[],activeElement:null};
var location={hash:"#"+AD},devicePixelRatio=1,addEventListener=()=>{},requestAnimationFrame=f=>{cagir=f},clearInterval=()=>{},setInterval=()=>0,window=globalThis;
var fetch=async u=>({ok:true,json:async()=>u==="/liste"?[[AD,"x"]]:JSON.parse(KAYIT)});
"""
    for ad in ORNEK:
        c = quickjs.Context()
        c.set("AD", ad)
        c.set("KAYIT", open(os.path.join(KOK, "panel", "kayitlar", ad + ".json"), encoding="utf-8").read())
        c.eval(kab + js.replace('"use strict";', ""))
        while c.execute_pending_job():
            pass
        q = json.loads(c.eval('hiz=12;var n=0;while(oynuyor&&n++<200000){simdi+=100;cagir(simdi)}JSON.stringify({t,son,kisa:$("kisa").textContent,dugme:$("oynat").textContent,n})'))
        assert q["t"] == q["son"] > 60 and q["kisa"] == "Vardım" and q["dugme"] == "Baştan oynat", q
