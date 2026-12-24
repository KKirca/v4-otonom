"""Yol kapatma secenekleri (dr/yol_kapatma.py) ve kor kontrol (scripts/yol_kontrol.py)."""
import networkx as nx
import pytest
from shapely.geometry import LineString, box

from dr import yol_kapatma as K
from scripts import yol_kapatma as Y
from scripts import yol_kontrol as C


def graf(tur="residential", tek_yon=()):
    """Arti kavsak: 0 ortada; 1 dogu, 2 bati, 3 kuzey, 4 guney; kollar 100 m. Dogu kolunun osmid'i 1."""
    G = nx.MultiDiGraph(crs="EPSG:32637")
    for n, (x, y) in enumerate([(0, 0), (100, 0), (-100, 0), (0, 100), (0, -100)]):
        G.add_node(n, x=float(x), y=float(y))
    for n in (1, 2, 3, 4):
        c = LineString([(0, 0), (G.nodes[n]["x"], G.nodes[n]["y"])])
        G.add_edge(0, n, length=100.0, geometry=c, osmid=n, highway=tur)
        if n not in tek_yon:
            G.add_edge(n, 0, length=100.0, geometry=c.reverse(), osmid=n, highway=tur)
    return G


def bina(x, y, a=5):
    return box(x - a, y - a, x + a, y + a)


def kapali(G, P, engel=(), **kw):
    return {r["yol"]["kenarlar"][0][1] for r in K.uygula(G, P, K.Kural(**kw), engel) if r["kapali"]}


def test_s0_bugunku_kuralla_ayni(sehir):
    from dr.routing import close_edges_near
    G = sehir[0]
    n = G.nodes[sorted(G)[7]]
    P = [bina(n["x"] + 30, n["y"] + 12), bina(n["x"] + 60, n["y"] - 28)]
    H = K.grafa_yaz(G, K.uygula(G, P, K.Kural()))
    n = close_edges_near(G, P, R=25.0)
    eski = {e[:3] for e in G.edges(keys=True, data=True) if e[3].get("closed")}
    assert n == len(eski) > 0 and eski == {e[:3] for e in H.edges(keys=True, data=True) if e[3].get("closed")}


def test_mesafe_sinirlari():
    P = [bina(50, 17)]  # dogu koluna 12 m
    assert kapali(graf(), P, R=10) == set() and kapali(graf(), P, R=15) == {1}


def test_cephe_yalniz_en_yakin_yol_ve_arka_sira():
    P = [bina(20, 14)]  # doguya 9 m, kuzeye 15 m
    assert kapali(graf(), P) == {1, 3, 2, 4} and kapali(graf(), P, cephe=True) == {1}
    arka = [bina(60, 22, 3)]
    on = arka + [bina(60, 10, 4)]  # yikik binayla yol arasinda saglam bina
    assert kapali(graf(), arka, engel=arka, cephe=True) == {1}
    assert kapali(graf(), arka, engel=on, cephe=True) == set() == kapali(graf(), arka, engel=on, gorus=True)


def test_genislik_dar_sokak_kapanir_genis_yol_gecikir():
    P = [bina(50, 12)]  # cizgiye 7 m
    assert kapali(graf("residential"), P, genislik=True) == {1}
    r = [x for x in K.uygula(graf("trunk"), P, K.Kural(genislik=True)) if x["gecikme"]]
    assert len(r) == 1 and not r[0]["kapali"]
    H = K.grafa_yaz(graf("trunk"), r)
    assert H[0][1][0]["delay"] == H[1][0][0]["delay"] == 50.0 and "closed" not in H[0][1][0]
    iki = P + [bina(50, -12)]  # iki yandan: 15 - 2 x 9,4 < 3,5
    assert kapali(graf("trunk"), iki, genislik=True) == {1}


def test_genislik_kaynaklari():
    assert K.genislik({"width": "7.5 m", "highway": "trunk"}) == 7.5
    assert K.genislik({"width": ["9", "6"], "highway": "trunk"}) == 6
    assert K.genislik({"lanes": "2", "highway": "secondary"}) == 7.5
    assert K.genislik({"lanes": "1", "highway": "residential"}) == 3.2
    assert K.genislik({"width": "bilinmiyor", "highway": "tertiary"}) == 7.0
    assert K.genislik({"highway": ["residential", "secondary"]}) == 6.4


def test_kose_binasi_kolu_kapatmaz():
    P = [bina(15, 15)]  # doguya ve kuzeye 10 m (govdeden), bati ve guneye kavsak ucundan
    assert kapali(graf(), P) == {1, 2, 3, 4} and kapali(graf(), P, kose=True) == {1, 3}
    cikmaz = [bina(112, 0)]  # dogu kolunun cikmaz ucunda: kavsak degil, kapanir
    assert kapali(graf(), cikmaz, kose=True) == {1}


def test_parca_ve_adres_erisimi():
    G, P = graf(), [bina(50, 10)]
    S = K.uygula(G, P, K.Kural(R=10, parca=True))
    i = [bool(r["kapali"]) for r in S].index(True)
    (a, b), = S[i]["kapali"]
    assert 30 < a < 45 < 55 < b < 70
    assert K.parca_kapali_mi(S[i], 60, 100) and not K.parca_kapali_mi(S[i], 80, 100)
    H = K.grafa_yaz(G, S)
    assert H[0][1][0]["closed"] and H[1][0][0]["closed"]  # kavsaktan kavsaga gecilmez
    bati = [r["yol"]["kenarlar"][0][1] for r in S].index(2)
    assert Y.adres_erisimi(H, S, [((bati, 50.0), (i, 10.0))]) == 1   # kapali yerden onceki adres
    assert Y.adres_erisimi(H, S, [((bati, 50.0), (i, 90.0))]) == 0   # arkasindaki
    assert Y.adres_erisimi(H, S, [((bati, 50.0), (i, 50.0))]) == 0   # icindeki
    tam = K.uygula(G, P, K.Kural(R=10))
    assert Y.adres_erisimi(K.grafa_yaz(G, tam), tam, [((bati, 50.0), (i, 10.0))]) == 0


def test_adres_erisimi_tek_yon():
    G = graf(tek_yon=(1,))  # dogu kolu yalniz 0 -> 1
    S = K.uygula(G, [], K.Kural())
    no = {r["yol"]["kenarlar"][0][1]: i for i, r in enumerate(S)}
    assert Y.adres_erisimi(G, S, [((no[2], 50.0), (no[1], 50.0))]) == 1
    assert Y.adres_erisimi(G, S, [((no[1], 50.0), (no[2], 50.0))]) == 0
    assert Y.iki_yonlu(G).has_edge(1, 0) and len(Y.iki_yonlu(G).edges) == 8


def test_cift_yonlu_yol_bir_kez_ve_graf_kopyasi():
    G = graf()
    assert len(K.yollar(G)) == 4 and K.kol_sayisi(G)[0] == 4
    K.grafa_yaz(G, K.uygula(G, [bina(50, 0)], K.Kural()))
    assert not any(d.get("closed") for *_, d in G.edges(data=True))


def test_rota_kapali_paralel_yolu_saymaz():
    G = graf()
    G.add_edge(0, 1, length=140.0, osmid=9)
    G[0][1][0]["closed"] = True
    assert Y.rotalar(G, [(0, 1), (2, 1)]) == [140.0, 240.0]
    G[0][1][1]["closed"] = True
    assert Y.rotalar(G, [(0, 1)]) == [None]


ETIKET = {n: "kararsiz" if n <= 13 else "acik" if n <= 53 else "kapali" if n <= 56 else "kismen" for n in range(1, 61)}


def test_kontrol_listesi_kor_ve_sabit():
    L = C.liste(ETIKET)
    assert len(L) == len(set(L)) == 23 and L == C.liste(dict(reversed(ETIKET.items())))
    assert set(range(1, 14)) <= set(L) and L[:13] != sorted(L)[:13]
    for yasak in ("kararsiz", "S0", "etiket", "http"):
        assert yasak not in C.SAYFA


def test_oneri_kurali():
    K_ = {"S0": range(20, 57), "S1-15": range(40, 57), "S3": range(50, 56), "S5": [54, 55, 56]}
    assert C.oneri(K_, ETIKET)[0] == "S1-15"                       # S3 bir kapaliyi kacirdi; S5 secime girmez
    assert C.oneri({**K_, "S3": range(40, 57)}, ETIKET)[0] == "S3"  # esitlikte yayina dayanan


def test_cevap_degerlendirme(tmp_path):
    L, K_ = C.liste(ETIKET), {"S0": range(1, 61), "S1-15": range(50, 57), "S3": [54, 55]}
    ayni = {i + 1: ("gorunmuyor" if ETIKET[n] == "kararsiz" else ETIKET[n]) for i, n in enumerate(L)}
    m = "\n".join(C.degerlendir(ayni, ETIKET, K_))
    assert "10 / 10" in m and "DEGISTI" not in m
    hepsi = {**ayni, **{i + 1: "kapali" for i, n in enumerate(L) if n == 5}}
    m = "\n".join(C.degerlendir(hepsi, ETIKET, K_))
    assert "1 / 13  {5: 'kapali'}" in m and "DEGISTI (once S1-15)" in m
    with pytest.raises(SystemExit):
        C.degerlendir({1: "acik"}, ETIKET, K_)
    d = tmp_path / "c.csv"
    d.write_text("resim,cevap\n1,acik\n1,kapali\n")
    with pytest.raises(SystemExit):
        C.cevap_oku(d)


def test_s7_kapali_belirsiz_acik():
    """S7: 9,4 m enkazdan sonra 3,5 m kalmiyorsa kapali; kalan yollarda bina 15 m icindeyse belirsiz (+50 m); yoksa acik."""
    import networkx as nx
    from shapely.geometry import box

    from dr import yol_kapatma as K
    G = nx.MultiDiGraph()
    G.add_node(1, x=0.0, y=0.0); G.add_node(2, x=100.0, y=0.0)
    G.add_edge(1, 2, 0, length=100.0, osmid=1, highway="residential")  # 6,4 m: enkaz 2,9 m'den cok girerse kapanir (uzaklik < 9,7)
    for uzak, bekle in ((9.0, (True, False)), (10.0, (False, True)), (15.0, (False, True)), (15.5, (False, False))):
        r, = K.uygula(G, [box(40, uzak, 50, uzak + 10)], K.SECENEKLER["S7"])
        assert (bool(r["kapali"]), r["belirsiz"]) == bekle, uzak
        H = K.grafa_yaz(G, [r])
        assert (bool(H[1][2][0].get("closed")), H[1][2][0].get("delay", 0.0)) == (bekle[0], 50.0 if bekle[1] else 0.0)
    G[1][2][0]["highway"] = "primary"  # 15 m genis: 16 m'deki bina enkazi yola girer ama 15 m disinda, S7 gecikme vermez
    r, = K.uygula(G, [box(40, 16, 50, 26)], K.SECENEKLER["S7"])
    assert not r["kapali"] and not r["gecikme"] and K.uygula(G, [box(40, 16, 50, 26)], K.SECENEKLER["S3"])[0]["gecikme"]
