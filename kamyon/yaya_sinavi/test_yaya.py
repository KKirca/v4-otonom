"""Yaya duzeneginin kendi testleri.   ./py -m pytest -q yaya_sinavi/test_yaya.py"""
import pathlib
import subprocess
import sys
import numpy as np
import pytest
from yaya_sinavi import carla_kos as CK, final_tablo as FT, kayit, kos as K, senaryo as Y


@pytest.mark.parametrize("tur", Y.TURLER)
def test_senaryo_tohumdan_ayni_cikar(tur):
    a, b = Y.yap(tur, 91), Y.yap(tur, 91)
    assert a[0]["A"] == b[0]["A"] and [e[0].wkt for e in a[0]["E"]] == [e[0].wkt for e in b[0]["E"]]
    assert len(a[1]["insan"]) == {"art_arda3": 3, "geri_giderken": 0}.get(tur, 0 if tur.startswith("yatan") else 1)
    if tur.startswith("yatan"):
        assert abs(a[1]["yatan"].area - 0.85) < 1e-6 and [e[1] for e in a[0]["E"] if e[2] == "yatan"] == [int(tur[5:]) / 100]


def test_yaya_duran_kamyona_yurumez_giden_kamyona_yurur():
    g = Y.Polygon(Y.C.dik(0, 0, 0))
    for hiz, degdi in ((0.0, False), (3.0, True)):
        q = Y.Insan([(2, 4, 0), (2, -4, 1.4)], 0.35, 1.7, None)
        q.sure = 0.0
        for _ in range(80):
            q.ilerle(g, hiz)
        assert g.intersects(q.sekil()) == degdi or q.bitti == degdi


@pytest.mark.parametrize("tur", ["kosan_yetiskin", "yatan45"])
def test_insani_gormeyen_surucu_carpar(tur):
    """Hakemin denetimi: insan noktalari silinince carpma yakalanmali."""
    r, _ = K.tek((tur, 90, "KOR"))
    assert r["carpti"] and r["temas"] == "ön" and not r["durulamaz"]


def test_final_tohumu_kazara_kosulmaz(monkeypatch):
    for ek in (["--ilk", "70000"], ["--ilk", "95", "--adet", "10"]):
        monkeypatch.setattr(sys, "argv", ["kos", *ek])
        with pytest.raises(SystemExit):
            K.main()


# ---- final duzenegi

def test_yeni_durumlar_sonda_ve_kosan_cocuk_gibi():
    assert Y.TURLER[:10] == ("yatan25", "yatan30", "yatan45", "kosan_cocuk", "kosan_yetiskin", "donen", "enkaz_arkasi", "onde_yuruyen", "art_arda3", "geri_giderken")
    assert Y.TURLER[10:] == ("kosan10", "kosan11", "kosan12")
    for tur in Y.TURLER[10:]:
        for tohum, boy, r in ((90, 1.1, 0.25), (91, 1.7, 0.35)):
            o = Y.yap(tur, tohum)[1]
            q = o["insan"][0]
            assert o["tetik"] == (float(tur[5:]), 1 / 3) and (q.yukseklik, q.r, q.V[1]) == (boy, r, 3.0)


def test_final_t5i_sinar(monkeypatch, tmp_path):
    """Gercek main() --final ile; kosucu sahte, hicbir final tohumu kosulmaz."""
    L = []
    _sahte_kos(monkeypatch, tmp_path, L)
    monkeypatch.setenv("YAYA_FINAL_HEAD", "test")
    monkeypatch.setattr(sys, "argv", ["kos", "--final"])
    K.main()
    assert len(L) == len(set(L)) == 13 * 30 * 3
    assert {q[2] for q in L} == {"T4", "T5", "kuzey"} and {q[1] for q in L} == set(range(70000, 70030)) and {q[0] for q in L} == set(Y.TURLER)
    assert CK.FINAL_AYAR == "T5"
    k = CK.eksik(None, [], "T5", final=True)
    assert k == [(ne, t) for ne in ("yatan", "kosan") for t in range(70000, 70012)]


class _Is:
    def __init__(self, r):
        self.r = r

    def result(self):
        return self.r


def _sahte_kos(monkeypatch, tmp_path, L, dur=None):
    """Surec havuzu ve kosucu yerine sahtesi: L'ye yazar; dur. kosuda Ctrl-C gibi kesilir."""
    class Havuz:
        def __init__(self, *k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *k):
            pass

        def submit(self, f, q):
            return q

    def biten(Q):
        for q in Q:
            if dur is not None and len(L) >= dur:
                raise KeyboardInterrupt
            L.append(q)
            yield _Is(({**dict.fromkeys(K.ALAN, 0), "tur": q[0], "tohum": q[1], "beyin": q[2], "olay_oldu": 1, "bitis": "geçti\nikinci satır", "olaylar": "a,b"}, []))
    monkeypatch.setattr(kayit, "ACIK", False)
    monkeypatch.setattr(K, "ProcessPoolExecutor", Havuz)
    monkeypatch.setattr(K, "as_completed", biten)
    monkeypatch.setattr(K, "YER", str(tmp_path))


def test_surdurme_yazilmis_satiri_yeniden_kosmaz(monkeypatch, tmp_path):
    L1, L2, L3 = [], [], []
    monkeypatch.setenv("YAYA_FINAL_HEAD", "test")
    monkeypatch.setattr(sys, "argv", ["kos", "--final"])
    _sahte_kos(monkeypatch, tmp_path, L1, dur=7)
    with pytest.raises(KeyboardInterrupt):
        K.main()
    csv_ = tmp_path / "final.csv"
    once = csv_.read_bytes()
    assert once.count(b"\n") == 8                               # baslik + 7: her satir bittigi anda diskte
    csv_.write_bytes(once + b"T5,yatan25,70")                   # yazarken kesilmis satir sonuc sayilmaz
    _sahte_kos(monkeypatch, tmp_path, L2)
    K.main()
    assert not set(L1) & set(L2) and len(L1) + len(L2) == 13 * 30 * 3 and csv_.read_bytes().startswith(once)
    son = csv_.read_bytes()
    _sahte_kos(monkeypatch, tmp_path, L3)
    K.main()                                                    # bitmis finalde hicbir sey kosulmaz
    assert L3 == [] and csv_.read_bytes() == son


def test_carla_surdurme_ve_gecersiz_yerine_siradaki():
    R = [{"ayar": "T5", "ne": "yatan", "tohum": str(70000 + i), "gecersiz": "yaya konamadi" if i in (2, 5) else ""} for i in range(12)]
    k = CK.eksik(None, R, "T5", final=True)
    assert [q for q in k if q[0] == "yatan"] == [("yatan", 70012), ("yatan", 70013)] and len([q for q in k if q[0] == "kosan"]) == 12
    R.append({"ayar": "T5", "ne": "yatan", "tohum": "70012", "gecersiz": "boy"})
    assert [q for q in CK.eksik(None, R, "T5", final=True) if q[0] == "yatan"] == [("yatan", 70013), ("yatan", 70014)]
    assert CK.eksik([("kosan", 1), ("kosan", 2)], [{"ayar": "T5", "ne": "kosan", "tohum": "1", "gecersiz": ""}], "T5") == [("kosan", 2)]


@pytest.mark.parametrize("M", [K, CK])
def test_final_tohumlari_kilitli(monkeypatch, M):
    monkeypatch.setattr(kayit, "ACIK", False)
    monkeypatch.delenv("YAYA_FINAL_HEAD", raising=False)
    monkeypatch.setattr(sys, "argv", ["x", "--final"])           # final.sh'nin denetimi olmadan final acilmaz
    with pytest.raises(SystemExit):
        M.main()
    for ek in (["yatan", "70000", "1"], ["kosan", "95", "10"]) if M is CK else (["--cikti", "final"],):
        monkeypatch.setattr(sys, "argv", ["x", *ek])
        with pytest.raises(SystemExit):
            M.main()
    for f in (lambda: Y.yap("yatan25", 70000), lambda: K.tek(("yatan25", 70000, "T5")), lambda: CK.tek(None, None, None, "yatan", 70000)):
        with pytest.raises(SystemExit):
            f()


def test_final_sh_kirli_klasorde_baslamaz(tmp_path):
    kod = pathlib.Path(K.__file__).with_name("final.sh").read_text()
    y = tmp_path / "kamyon" / "yaya_sinavi"
    y.mkdir(parents=True)
    (y / "final.sh").write_text(kod)
    g = lambda *k: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *k], cwd=tmp_path, check=True, capture_output=True)
    g("init", "-q"), g("add", "-A"), g("commit", "-qm", "t")
    (tmp_path / "yeni.txt").write_text("x")
    kos = lambda *k: subprocess.run(["bash", str(y / "final.sh"), *k], capture_output=True, text=True)
    assert kos().returncode == 1 and kos("hepsi").returncode == 1
    r = kos("hafif")
    assert r.returncode == 1 and "temiz degil" in r.stdout and not (tmp_path / "kamyon" / "logs").exists()


@pytest.mark.parametrize("hiz,uzak,beklenen", [(5.0, 14.0, 0), (5.0, 10.0, 0), (7.0, 10.0, 0), (12.0, 10.0, 1)])
def test_hic_fren_yapmayan_kamyon_mazur_gorulmez(hiz, uzak, beklenen):
    """Sabit hizla insanin cizgisine giden kamyon: uzaklik yeterliyse kosu durulabilir; sonradan yaklasmasi bunu degistirmez."""
    o, on, t = CK.Kosan(uzak), 40.0, 0.0
    while on > -5:
        o.adim(t, on, 0.0, True, hiz)
        on -= hiz * 0.05
        t += 0.05
    assert o.basladi is not None and uzak <= o.on + 0.05 * hiz and o.on <= uzak + hiz / 3 and o.durulamaz == beklenen


def test_carla_dort_uzaklik_ve_cisim():
    assert [CK.uzaklik(t) for t in range(70000, 70012, 2)] == [14, 12, 11, 10, 14, 12]
    assert not CK.cisme_carpti([(0, "walker.pedestrian.0001"), (0, "static.road")]) and CK.cisme_carpti([(0, "walker.pedestrian.0001"), (0, "static.pole")])


def test_karar_tablosu():
    r = lambda **k: {**dict.fromkeys(K.ALAN, 0), "beyin": "T5", "tur": "kosan10", "olay_oldu": 1, "bitis": "geçti", "en_yakin_m": 1.0, **k}
    R = [r(), r(carpti=1), r(carpti=1, durulamaz=1), r(olay_oldu=0), r(cisme_carpti=1), r(bitis="HATA x")]
    s = FT.say(R)
    assert (s["kosu"], s["olay_yok"], s["durulabilir"], s["carpma"], s["carpma_durulamaz"], FT.kayip(s)) == (6, 1, 3, 1, 1, 3)
    assert "TUTMADI" in FT.karar("x", R, 6) and "TUTTU" in FT.karar("x", [r()], 1) and "EKSİK" in FT.karar("x", [r()], 2)
    assert "yeterli veri yok" in FT.hafif([r()] * 23 + [r(olay_oldu=0)] * 7) and "yeterli veri yok" not in FT.hafif([r()] * 24 + [r(olay_oldu=0)] * 6)
    assert abs(FT.ust_sinir(59) - 0.0495) < 1e-3
