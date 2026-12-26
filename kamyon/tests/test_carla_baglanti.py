"""CARLA baglantisinin sunucusuz sinanabilen kisimlari."""
import math
import numpy as np
import carla
from beyin.arac import AracOlcu
from sim_carla import enkaz, sim as S


def test_eksen_cevirisi():
    t = carla.Transform(carla.Location(10, 5, 0), carla.Rotation(yaw=90))       # CARLA'da +y'ye (guneye) bakar
    x, y, a = S.poz(t, 2.0)
    assert np.allclose((x, y), (10, -7)) and abs(a + math.pi / 2) < 1e-9        # haritada -y'ye bakar, y ters


def test_kutu_ekseni():
    enkaz._KUTU["deneme"] = (0.0, 1.0, 2.0, 0.5)                                # CARLA'da merkez +1 y: haritada -1
    P = enkaz._kutu("deneme", 0, 0, 0.0)
    assert np.allclose(P.mean(0), (0, -1)) and np.allclose(np.ptp(P, axis=0), (4, 1))
    del enkaz._KUTU["deneme"]


def test_beyin_iki_simulatorde_ayni_arayuz():
    from sim_hafif.sim import HafifSim
    for m in ("gozlem", "uygula", "kapat"):
        assert callable(getattr(S.CarlaSim, m)) and callable(getattr(HafifSim, m))


def test_ackermann_duzeltmesi_icteki_tekeri_buyutur():
    A, iz = AracOlcu(5.204, 2.627, 2.665, 1.396), 1.78
    td = math.tan(math.radians(35))
    ic = math.degrees(math.atan(td / (1 - td * iz / (2 * A.dingil))))
    assert 40 < ic < 45                                                         # 70 derece sinirinin icinde
