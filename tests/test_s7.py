"""S7 (K-19, model binalarinin varsayilan kurali): rota kodu, web API'si ve taze sinamayla ayni karar. 25 m secenektir."""
import inspect
import json
from pathlib import Path

import pytest
from shapely.geometry import box

pytest.importorskip("flask")
from dr import model_isaret as M
from dr import senaryo
from dr import yol_kapatma as K
from dr.belirsiz import rota_riski
from tests.conftest import ADIM, X0, Y0, _latlon, sahte_sehir

ROOT = Path(__file__).resolve().parents[1]


def bina(x, y, r=5):
    return box(X0 + x - r, Y0 + y - r, X0 + x + r, Y0 + y + r)


def kenar(G, u, v):
    return G[u][v][0]


def test_varsayilan_kural_s7_25_metre_secenek():
    assert M.KURALLAR == ("S7", "25m")
    for fn in (M.uygula, senaryo.senaryo_kur):
        assert inspect.signature(fn).parameters["kural"].default == "S7"
    with pytest.raises(ValueError):
        M.uygula(sahte_sehir()[0], {"kapat": [], "belirsiz": []}, kural="15m")


def test_s7_uc_mesafe():
    """Yol 6,4 m, enkaz 9,4 m: bina kenari yol cizgisine 5 m -> kapali; 14 m -> belirsiz; 20 m -> S7'de acik, 25 m kuralinda kapali."""
    for uzak, s7 in ((5, "kapali"), (14, "belirsiz"), (20, "")):
        b = {"kapat": [bina(50, uzak + 5)], "belirsiz": []}
        G, H = sahte_sehir()[0], sahte_sehir()[0]
        kap, bel = M.uygula(G, b, kural="S7")
        d = kenar(G, 0, 1)
        assert ("kapali" if d.get("closed") else "belirsiz" if d.get("uncertain") else "") == s7
        assert (kap, bel) == {"kapali": (2, 0), "belirsiz": (0, 2), "": (0, 0)}[s7]
        assert d.get("delay", 0) == (50 if s7 == "belirsiz" else 0) and d.get("neden") == ("model" if s7 == "kapali" else None)
        M.uygula(H, b, kural="25m")
        assert kenar(H, 0, 1)["closed"]


def test_s7_onceki_nedeni_ve_gecikmeyi_korur_supheli_binalar_ayni_kalir():
    G = sahte_sehir()[0]
    kenar(G, 0, 1).update(closed=True, neden="hasar")
    kenar(G, 1, 0)["delay"] = 100.0
    M.uygula(G, {"kapat": [bina(50, 19)], "belirsiz": []}, kural="S7")
    assert kenar(G, 0, 1)["neden"] == "hasar" and not kenar(G, 0, 1).get("uncertain")
    assert kenar(G, 1, 0)["uncertain"] and kenar(G, 1, 0)["delay"] == 100.0
    a, b = sahte_sehir()[0], sahte_sehir()[0]
    supheli = {"kapat": [], "belirsiz": [bina(50, 25)]}
    assert M.uygula(a, supheli, kural="25m") == M.uygula(b, supheli) == (0, 2)  # 0,50-0,60 isaretleri K-18'deki gibi


# ------------------------------------------------------------ taze sinamayla ayni karar (gercek Islahiye verisi)
@pytest.fixture(scope="module")
def islahiye():
    from dr import islahiye as I
    from dr.routing import load_graph
    try:
        br, engel = I.bright(3)[0], I.binalar()
        with pytest.MonkeyPatch.context() as mp:
            mp.chdir(ROOT)
            mp.setattr("dr.overpass.requests.post", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("internet yok")))
            return load_graph(*I.genis_kutu(), tarih=I.TARIH), br, engel
    except (Exception, SystemExit) as e:
        pytest.skip("Islahiye verisi yok: {}".format(type(e).__name__))


def durum(d):
    return "kapali" if d.get("closed") else "belirsiz" if d.get("uncertain") else ""


def test_rota_kodu_181_yolda_taze_sinamayla_birebir_ayni(islahiye, monkeypatch):
    from scripts import yol_etiket as E
    from scripts import yol_taze as T
    G, br, engel = islahiye
    monkeypatch.setattr(T, "KARSILASTIR", ("S7",))
    beklenen = T.durumlar(G, br, engel)["S7"]
    H = G.copy()
    M.uygula(H, {"kapat": br, "belirsiz": []}, kural="S7")
    S = E.oku("taze_secim.csv")
    rota = {int(r["no"]): durum(H[int(r["u"])][int(r["v"])][int(r["k"])]) for r in S}
    kayitli = json.loads((ROOT / "logs/yol_taze_kuzey.json").read_text())["durum"]["S7"]
    assert len(rota) == 181 and rota == beklenen == {int(n): d for n, d in kayitli.items()}
    assert {d: sum(x == d for x in rota.values()) for d in ("kapali", "belirsiz", "")} == {
        d: sum(x == d for x in kayitli.values()) for d in ("kapali", "belirsiz", "")} and set(rota.values()) == {"kapali", "belirsiz", ""}


def test_model_isaretleriyle_butun_yollar_karsilastirma_koduyla_ayni(islahiye):
    G = islahiye[0]
    P = M.oku(ROOT / M.dosya("islahiye"), G.graph["crs"])["kapat"]
    H = G.copy()
    M.uygula(H, {"kapat": P, "belirsiz": []}, kural="S7")
    n = 0
    for r in K.uygula(G, P, K.SECENEKLER["S7"]):
        for u, v, k, _ in r["yol"]["kenarlar"]:
            assert durum(H[u][v][k]) == ("kapali" if r["kapali"] else "belirsiz" if r["belirsiz"] else "")
            n += 1
    assert n == len(G.edges)


# ------------------------------------------------------------ senaryo ve web
KUTU = (X0 - 5, Y0 - 5, X0 + 305, Y0 + 505)  # sahte sehrin sol 4 sutunu saha, sagi saha disi


@pytest.fixture
def web(monkeypatch, tmp_path):
    """Sahte sehirde gercek senaryo_kur ve gercek API; bina: 0-1 sokaginin 5 m yaninda."""
    from web.app import create_app
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(senaryo.MODEL_SAHALARI, "ISLAHIYE_MODEL", {"ad": "Sahte", "isaret": "sahte", "kutu_utm": KUTU})
    yuklenen = []

    def yukle(*kutu, tarih=None):
        yuklenen.append(kutu)
        return sahte_sehir()[0]
    monkeypatch.setattr(senaryo, "load_graph", yukle)

    def kur(*binalar):
        from pyproj import Transformer
        from shapely.ops import transform
        geri = Transformer.from_crs("EPSG:32637", "EPSG:4326", always_xy=True).transform
        M.yaz(M.dosya("sahte"), [transform(geri, b) for b in binalar], [0.9] * len(binalar), 0.6)
        return create_app().test_client()
    kur.yuklenen = yuklenen
    return kur


def _rota(c, a, b, kural="S7"):
    p = lambda q: "{},{}".format(*_latlon(X0 + q[0], Y0 + q[1]))
    r = c.get("/api/rota?aoi=ISLAHIYE_MODEL&kural={}&a={}&b={}".format(kural, p(a), p(b)))
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def test_s7_genis_ag_ve_saha_siniri(web):
    c = web(bina(50, 10))
    j = c.get("/api/senaryo?aoi=ISLAHIYE_MODEL").get_json()  # varsayilan
    v = c.get("/api/senaryo?aoi=ISLAHIYE_MODEL&kural=25m").get_json()
    genis, dar = web.yuklenen
    assert genis[0] < dar[0] - 0.01 and genis[1] < dar[1] - 0.008 and genis[2] > dar[2] + 0.01 and genis[3] > dar[3] + 0.008  # ~1 km her yana
    assert j["ozet"]["kural"] == "S7" and v["ozet"]["kural"] == "25m" and "saha" not in v and "bilinmiyor" not in v
    # saha disi: 3-4 ve 4-5 yatay sokaklari (12) + son iki sutunun dikeyleri (10)
    assert len(j["bilinmiyor"]["coordinates"]) == 22 and len(j["yollar"]["coordinates"]) == 60 - 22 and len(v["yollar"]["coordinates"]) == 60
    assert j["saha"][0] < j["saha"][2] and j["saha"][1] < j["saha"][3]


def test_acik_rota_isaretsiz(web):
    r = _rota(web(bina(50, 10)), (0, 200), (200, 200))
    assert r["en_kisa"]["risk"]["belirsiz_m"] == r["en_kisa"]["risk"]["saha_disi_m"] == 0 and r["en_kisa"]["saha_disi"] is None
    assert "temizleme" not in r


def test_belirsiz_ve_saha_disi_rotada_bildirilir(web):
    c = web(*[bina(50, 100 * i + 19) for i in range(6)])  # ilk sutundaki butun yatay sokaklar belirsiz
    r = _rota(c, (0, 0), (500, 0))
    for ad in ("en_kisa", "en_guvenli"):
        assert r[ad]["risk"]["belirsiz_m"] == pytest.approx(100) and r[ad]["risk"]["saha_disi_m"] == pytest.approx(200)
        assert len(r[ad]["saha_disi"]["coordinates"]) == 2


def test_rota_yoksa_engeller_numarali_nedenli(web, monkeypatch):
    c = web(*[bina(50, 100 * i + 10) for i in range(6)], *[bina(150, 100 * i + 10) for i in range(6)])
    r = _rota(c, (0, 0), (300, 0))
    assert r["en_kisa"] is None and r["temizleme"]["kapali_segment"] == 2
    E = r["temizleme"]["engeller"]
    assert [e["no"] for e in E] == [1, 2] and all(e["neden"] == "model" and "Model" in e["neden_metni"] for e in E)
    assert [e["uzunluk_m"] for e in E] == [100, 100] and E[0]["yer"][1] < E[1]["yer"][1]
    lat, lon = _latlon(X0 + 50, Y0)
    assert E[0]["yer"] == pytest.approx([lat, lon], abs=1e-5)


def test_engel_nedenleri_uc_kaynak():
    G = sahte_sehir()[0]
    kenar(G, 0, 1).update(closed=True, neden="hasar")
    kenar(G, 1, 2).update(closed=True, neden="fay", fault=True)
    kenar(G, 2, 3).update(closed=True, neden="model", model=True)
    E = senaryo.engeller(G, [(0, 1), (1, 2), (2, 3)])
    assert [e["neden_metni"].split(":")[0] for e in E] == ["EMSR", "Fay kırığı", "Model"]


def test_maras_varsayilan_s7_ile_acilir_25m_secenek(monkeypatch, tmp_path):
    """Kahramanmaras sayfasi (sahte yol agi, gercek kutu): varsayilan S7 ve genis ag; 25 m secilince eski dar ag."""
    from web.app import create_app
    monkeypatch.chdir(tmp_path)
    kutular = []
    monkeypatch.setattr(senaryo, "load_graph", lambda *k, tarih=None: kutular.append(k) or sahte_sehir()[0])
    c = create_app().test_client()
    a, b = (c.get("/api/senaryo?aoi=MARAS_MODEL" + e) for e in ("", "&kural=25m"))
    assert a.status_code == b.status_code == 200
    a, b = a.get_json(), b.get_json()
    assert a["ozet"]["kural"] == "S7" and "saha" in a and b["ozet"]["kural"] == "25m" and "saha" not in b
    assert kutular[1] == senaryo.MODEL_SAHALARI["MARAS_MODEL"]["kutu"] and kutular[0][0] < kutular[1][0]


def test_emsr_bolgesinde_s7_hicbir_seyi_degistirmez():
    from web.app import create_app
    cagri = []

    def kur(aoi, tarih, **k):
        cagri.append(k)
        return sahte_sehir()[0], {}
    c = create_app(kur).test_client()
    a, b = (c.get("/api/senaryo?aoi=AOI17" + e).get_json() for e in ("", "&kural=25m"))
    assert cagri == [{}] and a.pop("istenen_kural") == "S7" and b.pop("istenen_kural") == "25m" and a == b
    assert c.get("/api/senaryo?aoi=AOI17&kural=yok").status_code == 400


def test_saha_disi_sinir_kenari_bilinmiyor_sayilir():
    G = sahte_sehir()[0]
    n = senaryo.saha_disi_isaretle(G, (X0 - 5, Y0 - 5, X0 + 150, Y0 + 505))
    assert kenar(G, 1, 2).get("saha_disi") and not kenar(G, 0, 1).get("saha_disi") and n == sum(bool(d.get("saha_disi")) for *_, d in G.edges(data=True))
    assert rota_riski(G, [0, 1, 2])["saha_disi_m"] == 100
