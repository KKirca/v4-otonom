"""Ortak düzen (sim/ortak*.py): koşullar, dar geçit, son çare ayarı, bildirim dosyası, senaryo dosyası."""
import ast
import json
import pathlib

import networkx as nx
import numpy as np
import pytest
from shapely.geometry import LineString, Point, box

from sim import kosu, ortak, ortak_kos, ortak_senaryo, rota, sehir
from sim.arac import KAMYON, ORTAK, Arac
from sim.bildirim import yazici
from sim.dunya import Dunya, Engel
from sim.surucu import Surucu


def test_ortak_kosullar_ve_eski_ayar():
    o = ortak.KAMYON
    assert (o.boy, o.en, o.dingil, o.gecikme, o.gecit) == (8.0, 2.5, 4.5, 0.2, 3.1) and np.degrees(o.maks_direksiyon) == pytest.approx(35)
    assert ortak.HIZ * 3.6 == pytest.approx(25) and ortak.YAVAS * 3.6 == pytest.approx(10) and ortak.YOL_DISI == 0.5
    L = ortak.LIDAR_ORTAK
    assert (L.menzil, L.yatay, L.gurultu) == (40.0, 720, 0.03)
    assert np.degrees(KAMYON.maks_direksiyon) == pytest.approx(40) and KAMYON.gecikme == KAMYON.gecit == 0 and KAMYON.pay == 0.10


def test_saf_gecikme_ve_fren_geri_kacirmaz():
    a = Arac(0, 0, 0, 5.0, ORTAK)
    for i in range(5):
        a.adim(0.05, 0.0, 0.3)
        assert (a.direksiyon > 0) == (i >= 4)            # 4 adım = 0,2 s sonra ulaşır
    a = Arac(0, 0, 0, 2.0, ORTAK)
    en_az = 9
    for _ in range(60):
        a.adim(0.05, -4.0 if a.v > 0 else 0.0, 0.0); en_az = min(en_az, a.v)
    assert en_az >= 0 and a.v == 0


def _yol():
    G = nx.MultiDiGraph()
    for n, (x, y) in enumerate([(0, 0), (70, 0), (150, 0), (70, 70), (150, 70)]):
        G.add_node(n, x=float(x), y=float(y))
    for u, v in ((0, 1), (1, 2), (1, 3), (3, 4), (4, 2)):
        sehir.kenar_ekle(G, u, v, 7.0)
    return G


def _kos(G, engeller, sure=250, **ayar):
    return kosu.kos(G, Dunya(sehir.yol_alani(G), [Engel(e, 1.2) for e in engeller]), 0, 2, kosu.bas_poz(G, [0, 1, 2]), yol=[0, 1, 2], sure=sure, olcu=ortak.KAMYON, lidar=ortak.LIDAR_ORTAK,
                    izlenen=engeller, **ortak.SURUCU, **ayar)


def test_dar_gecide_girmez_genise_girer_ve_yaninda_yavaslar():
    kesit = [LineString([(110, -5), (110, 5)])]
    r = _kos(_yol(), [box(108, -4.5, 111, 0.1)], kesitler=kesit)         # 3,4 m kalır
    assert r["vardi"] and r["dar_denendi"] and not r["bildirimler"] and r["engel_yani_hiz"] * 3.6 <= 10.5
    r = _kos(_yol(), [box(108, -4.5, 111, 0.8)], kesitler=kesit)         # 2,7 m kalır: kamyon sığar ama iki yanda 0,3 m yok
    assert r["vardi"] and not r["dar_denendi"] and {r["bildirimler"][0]["u"], r["bildirimler"][0]["v"]} == {1, 2}


def _tek_model_yolu():
    """Hedefe iki yol: biri modelin kapattığı (gerçekte boş), öbürü gerçekten kapalı."""
    G = _yol()
    for u, v in ((3, 4), (4, 3)):
        G[u][v][0].update(closed=True, neden="model")
    return G


def test_son_care_kapaliyken_durur_ve_acik_yol_yok_der():
    r = _kos(_tek_model_yolu(), [box(108, -4.5, 111, 4.5)])
    assert r["durum"] == "CARESIZ" and not r["vardi"] and not r["carpisma"] and r["olaylar"][-1]["neden"] == "açık yol yok"
    assert not any(o["olay"] == "isaret_yok_sayildi" for o in r["olaylar"])


def test_son_care_acikken_modelin_kapattigi_yolu_dener():
    r = _kos(_tek_model_yolu(), [box(108, -4.5, 111, 4.5)], sure=400, son_care=True)
    assert r["vardi"] and any(o["olay"] == "isaret_yok_sayildi" for o in r["olaylar"])


@pytest.mark.parametrize("son_care", [False, True])
def test_baslangicta_yol_yoksa(son_care):
    G = _yol()
    for u, v in ((1, 2), (2, 1), (4, 2), (2, 4)):
        G[u][v][0].update(closed=True, neden="model")
    s = Surucu(G, 0, 2, ortak.harita("izgara")[2], (3.0, 0.0, 0.0), olcu=ortak.KAMYON, son_care=son_care)
    assert (s.durum == "SUR") == son_care
    if not son_care:
        assert s.olaylar[-1]["neden"] == "açık yol yok" and s.adim(0.05, 0.0, 0.0) == (0.0, 0.0)


def test_ilk_kavsak_geride_kalinca_kavsak_yerleri_yigilmaz():
    """Kamyon ilk kavşağı geçmişken kurulan rotada kavşak yerleri artar (kapalı yol doğru adla bildirilir)."""
    G = _yol(); yol = [0, 1, 3, 4, 2]
    s = Surucu(G, 0, 2, ortak.harita("izgara")[2], (0.0, 0.0, 0.0), olcu=ortak.KAMYON)
    from sim.referans import Alan
    s.alan = Alan(sehir.yol_alani(G))
    s._rota_kur(yol, None, (40.0, -1.0, 0.0))
    assert s.kavsak_s[0] == 0 and all(b - a > 20 for a, b in zip(s.kavsak_s[:-1], s.kavsak_s[1:]))


def test_yarida_kalan_yerinde_donus_yeniden_planlanir():
    """Yerinde dönüş yarıda kalınca 'açık yol yok' denmez; aynı dönüş durulan yerden yeniden planlanır."""
    from sim.referans import Alan
    G = _yol()
    s = Surucu(G, 0, 2, Alan(sehir.yol_alani(G)), (60.0, -1.0, 0.0), olcu=ortak.KAMYON, yol=[0, 1, 2])
    s.harita.guncelle(np.array([[20.0, 0.0, 0.0]]), 60.0, -1.0, 0.0)
    s.donus, s.sonra, s.durum = (1, [1, 2]), (lambda: None), "SUR"
    s._yeniden_cik()
    assert s.durum == "PARCA" and s.sonra is not None and s.olaylar[-1]["olay"] == "yerinde_don"
    s.donus = (1, [1, 2]); s._rota_kur([0, 1, 2], None, (60.0, -1.0, 0.0))
    s.yeniden = 2; s._yeniden_cik()
    assert s.durum == "CARESIZ"                          # sonsuza kadar denenmez


def test_varsayilan_son_care_kapali():
    import inspect
    assert inspect.signature(Surucu.__init__).parameters["son_care"].default is False


def test_bildirim_dosyasi(tmp_path):
    f = tmp_path / "bildirimler.jsonl"
    cevir = ortak.enlem_boylam(ortak.yerel_crs(*ortak.TURKOGLU))
    r = _kos(_yol(), [box(108, -4.5, 111, 4.5)], bildir=yazici(str(f), cevir, senaryo="deneme"))
    B = [json.loads(q) for q in f.read_text().splitlines()]
    assert len(B) == len(r["bildirimler"]) == 1
    b = B[0]
    assert set(b) >= {"zaman", "enlem", "boylam", "yol", "kanit"} and b["enlem"] == pytest.approx(37.387, abs=0.002) and b["boylam"] == pytest.approx(36.848 + 110 / 88600, abs=0.0003)
    assert b["kanit"]["gereken_m"] == 3.1 and b["kanit"]["en_genis_bosluk_m"] < 1 and b["kanit"]["engel_hucresi_8m"] > 5 and b["kanit"]["bekleme_s"] >= 14
    yazici(str(f), None)({**r["bildirimler"][0], "bekleme_s": 1, "manevra_denemesi": 0, "engel_hucresi_8m": 1})
    assert json.loads(f.read_text().splitlines()[1])["enlem"] is None


def test_izgara_4x4_ve_her_yere_gidilir():
    G, alan, _ = ortak.harita("izgara")
    assert len(G) == 16 and G.number_of_edges() == 48 and alan.geom_type == "Polygon"
    assert all(rota.kamyon_rotasi(G, a, b)[0] for a in G for b in G if a != b)


def _isaretli(c, q):
    """Çizgiye işaretli uzaklık (solda +)."""
    s = c.project(Point(q)); a, b = c.interpolate(max(s - 0.5, 0)), c.interpolate(min(s + 0.5, c.length))
    return float(np.sign((b.x - a.x) * (q[1] - a.y) - (b.y - a.y) * (q[0] - a.x))) * c.distance(Point(q))


@pytest.mark.parametrize("asama,tohum", [("surus", 0), ("gecme", 0), ("gecme", 4), ("kapali", 2)])
def test_senaryo_dosyasi_gidis_donus(asama, tohum, tmp_path):
    s = ortak_senaryo.uret(asama, tohum)
    assert s == ortak_senaryo.uret(asama, tohum)
    yer = ortak_senaryo.yaz(s, str(tmp_path))
    assert yer.endswith("{}_{}.json".format(asama, tohum))
    H = ortak_kos.hazirla(json.load(open(yer)))
    assert H["tasima"] == (pytest.approx(0, abs=0.02),) * 2 and len(H["dunya"].engeller) == len(s["engeller"])
    assert H["dunya"].carpisma(*kosu.bas_poz(H["G"], H["yol"]), 0) is None
    assert len(H["kapali"]) == len(s["beklenen"]["kapali_yollar"]) and len(H["kesit"]) == (s["tur"] == "dar" and asama == "gecme")
    if asama == "gecme" and s["tur"] == "tek":        # yazılan boşluk gerçek boşluktur: enkaz ucundan karşı yol kenarına
        E = [q.sekil for q in H["dunya"].engeller]
        c, w, y = next((*ortak_senaryo._kenar(H["G"], u, v), (u, v)) for u, v in zip(H["yol"][:-1], H["yol"][1:]) if ortak_senaryo._kenar(H["G"], u, v)[0].distance(E[-1]) < 3.0)
        sol, sag = (max(max(yan * _isaretli(c, q) for q in e.exterior.coords) for e in E) for yan in (1, -1))
        assert w / 2 - min(sol, sag) == pytest.approx(s["beklenen"]["bosluk_m"][0], abs=0.1)


def test_baska_sistemin_en_kisa_dosyasi():
    s = {"harita": {"ad": "izgara"}, "A": [-120, -115], "B": [40, -40], "engeller": [{"poligon": [[0, 0], [1, 0], [1, 1]]}], "asama": "dis", "tohum": "yusuf_1"}
    H = ortak_kos.hazirla(s)
    assert H["a"] == 0 and H["b"] == 9 and not H["bilinen"] and H["yol"][0] == 0
    assert 0 <= ortak_kos._sayi("yusuf_1") < 100000 and ortak_kos._sayi(4003) == 4003


def test_hakem_ve_csv(tmp_path):
    r = {"carpisma": None, "yol_disi": 0.4, "dar_denendi": False, "bildirimler": [], "vardi": True, "durum": "VARDI", "asama": "gecme", "tohum": 1, "sure": 9.0, "mesafe": 5.0, "en_az_bosluk": 0.5, "tur": "tek", "harita": "izgara", "engel_yani_hiz": 2.0}
    d = ortak_kos.degerlendir
    assert d(r, set()) == [] and d({**r, "yol_disi": 0.51}, set()) and d({**r, "dar_denendi": True}, set()) and d({**r, "carpisma": {"tur": "enkaz"}}, set()) and d({**r, "vardi": False}, set())
    k, y = {frozenset((1, 2))}, [{"u": 2, "v": 1}]
    assert d(r, k) == ["kapalı yolu bildirmedi"] and d({**r, "bildirimler": y}, k) == [] and d({**r, "bildirimler": y}, set()) == ["yanlış kapalı bildirimi"] and d({**r, "bildirimler": y}, set(), bilinen=False) == []
    assert d({**r, "vardi": False, "durum": "CARESIZ"}, set(), varis=False) == []
    t = {**r, "gecti": True, "neden": []}
    ortak_kos.csv_yaz([t], "basit", str(tmp_path))
    ortak_kos.csv_yaz([{**t, "tohum": 2}], "basit", str(tmp_path))
    L = (tmp_path / "gecme_basit.csv").read_text().splitlines()
    assert len(L) == 3 and L[0].startswith("tohum,vardi_mi,carpti_mi,sure_s,yol_m,en_yakin_gecis_m")
    with pytest.raises(SystemExit):
        ortak_kos.csv_yaz([t], "basit", str(tmp_path))


def test_surucu_kodu_engeli_simulatorden_almaz():
    """Karar kodu dünyayı, senaryoyu, hakemi ya da CARLA'yı içe aktarmaz; Surucu'ya engel listesi verilmez."""
    kok = pathlib.Path(__file__).parent.parent / "sim"
    yasak = {"dunya", "kosu", "senaryo", "ortak_senaryo", "ortak_kos", "ortak_maras", "ortak_carla", "maras", "carla_kosu", "lidar", "sinav"}
    for ad in ("surucu", "planla", "algi", "kontrol", "konum", "referans", "rota", "arac"):
        for n in ast.walk(ast.parse((kok / (ad + ".py")).read_text())):
            if isinstance(n, ast.ImportFrom):
                adlar = {(n.module or "").split(".")[-1]} | ({a.name for a in n.names} if n.module == "sim" else set())
            elif isinstance(n, ast.Import):
                adlar = {a.name.split(".")[-1] for a in n.names}
            else:
                continue
            assert not adlar & (yasak | {"carla"}), (ad, adlar)
    import inspect
    assert not {"dunya", "engeller", "kesitler", "izlenen", "beklenen"} & set(inspect.signature(Surucu.__init__).parameters)


def test_osm_kirpma_ve_xml():
    """Kutunun dışına çıkan yol, içerideki ardışık parçalara bölünür; XML okunabilir ve koordinat korunur."""
    import xml.etree.ElementTree as ET

    import pyproj

    from sim import maras_xodr as M
    ileri = pyproj.Transformer.from_crs(4326, M.PROJ, always_xy=True)
    N = {i: (M.MERKEZ[0], M.MERKEZ[1] + d) for i, d in enumerate([0.0, 0.001, 0.02, 0.002, 0.003])}      # 2 numaralı düğüm kutunun dışında
    P = M.kirp(N, [{"nodes": [0, 1, 2, 3, 4], "tags": {"highway": "residential", "name": 'A "B" & C'}}], ileri)
    assert [p for p, _ in P] == [[0, 1], [3, 4]]
    k = ET.fromstring(M.osm_xml(N, P))
    assert len(k.findall("node")) == 4 and len(k.findall("way")) == 2 and float(k.find("node").get("lat")) == pytest.approx(M.MERKEZ[0])
    assert ileri.transform(M.MERKEZ[1], M.MERKEZ[0]) == pytest.approx((0, 0), abs=1e-6)
