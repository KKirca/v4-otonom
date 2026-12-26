"""Harita cevirici. Kuzey'in yol agi (graf) -> bizim serit haritamiz; bizim serit haritamiz -> Kuzey'in grafi. Yol yuzeyi iki yonde de AYNEN tasinir (ayni cokgen)."""
import hashlib
import math
import numpy as np
from shapely import wkt
from shapely.geometry import LineString
from shapely.ops import substring
from beyin.harita import KOSE_DOLGU, Harita, Parca

KIRP = 7.0                       # kavsak ici: dugumden bu kadar uzakta serit biter, donus baglantisi baslar


def _yonlu(g, G, u):
    c = np.asarray(g.coords)[:, :2]
    p = np.array(G["nodes"][str(u)])
    return c if np.hypot(*(c[0] - p)) <= np.hypot(*(c[-1] - p)) else c[::-1]


def _saga(c, d):
    t = np.gradient(c, axis=0)
    t /= np.hypot(*t.T)[:, None] + 1e-9
    return c + d * np.c_[t[:, 1], -t[:, 0]]


def _bez(p0, a0, p1, a1):
    """Iki serit ucunu birlestiren puruzsuz egri (~1 m aralik)."""
    d = math.dist(p0, p1)
    k = d * 0.42
    t = np.linspace(0, 1, max(4, int(d) + 1))[:, None]
    q0, q1 = p0 + k * np.array([math.cos(a0), math.sin(a0)]), p1 - k * np.array([math.cos(a1), math.sin(a1)])
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * q0 + 3 * (1 - t) * t ** 2 * q1 + t ** 3 * p1


class GrafHarita(Harita):
    """Harita ile ayni arayuz; OpenDRIVE yerine Kuzey'in grafindan ve yol cokgeninden kurulur."""

    def __init__(self, sn, onbellek):
        G = sn["G"]
        self.ad, self.izdusum = "kuzey", None
        self.xodr = "graf " + hashlib.sha1((sn["yol_wkt"] + repr(sorted(map(repr, G["edges"])))).encode()).hexdigest()
        self.alan = sn["yol_alani"] if "yol_alani" in sn else wkt.loads(sn["yol_wkt"])
        self.parcalar, giren, cikan = [], {}, {}
        for i, (u, v, w, g) in enumerate(G["edges"]):
            c = _yonlu(wkt.loads(g), G, u)
            L = LineString(c)
            k = min(KIRP, L.length / 2 - 1.5)
            m = np.asarray(substring(L, k, L.length - k).coords)
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(m, axis=0).T))]
            z = np.linspace(0, s[-1], max(3, int(round(s[-1])) + 1))
            m = _saga(np.c_[np.interp(z, s, m[:, 0]), np.interp(z, s, m[:, 1])], float(w) / 4)
            p = Parca(len(self.parcalar), (i, 0, 1), m, float(w) / 2, False)
            self.parcalar.append(p)
            cikan.setdefault(u, []).append((v, p))
            giren.setdefault(v, []).append((u, p))
        for n, L in giren.items():
            for u, p in L:
                for v, q in cikan.get(n, []):
                    if u == v and len(cikan[n]) > 1 or p is q:                      # U donusu yok (iki surucude de)
                        continue
                    if u == v:
                        continue
                    b = Parca(len(self.parcalar), (10000 + len(self.parcalar), 0, 1), _bez(p.xy[-1], p.aci[-1], q.xy[0], q.aci[0]), min(p.gen, q.gen), True)
                    self.parcalar.append(b)
                    p.sonra.append(b.no); b.once.append(p.no)
                    b.sonra.append(q.no); q.once.append(b.no)
        self.giren = giren
        self._agac()
        self._klasor, self._ust, self._alt = onbellek, None, None
        self._yuzey(onbellek)

    def yol_poligonu(self, dolgu=KOSE_DOLGU):
        """Gercek yol yuzeyi. dolgu 8: koseler daha yuvarlak olabilir; 0: koseler sivri (konum duzeltmenin aralik uclari)."""
        if dolgu == KOSE_DOLGU:
            return self.alan
        return self.alan.buffer(dolgu).buffer(-dolgu) if dolgu > KOSE_DOLGU else self.alan.buffer(-2.8, join_style="mitre").buffer(2.8, join_style="mitre").intersection(self.alan)


# ---- bizim -> Kuzey ----
def _zincirler(h):
    """Kavsaktan kavsaga serit zincirleri: [(parcalar, giris kavsagi, cikis kavsagi)]"""
    import carla
    m = carla.Map(h.ad, h.xodr)
    J = {}
    for p in h.parcalar:
        if p.kavsak:
            w = m.get_waypoint_xodr(p.anahtar[0], p.anahtar[2], 0.05) or m.get_waypoint_xodr(p.anahtar[0], p.anahtar[2], 0.0)
            J[p.no] = ("J", w.get_junction().id if w is not None and w.is_junction else -p.no)
    P, gor, Z = h.parcalar, set(), []
    for p in P:
        if p.kavsak or p.no in gor or any(not P[q].kavsak and len(P[q].sonra) == 1 for q in p.once):
            continue
        z = [p.no]
        while len(P[z[-1]].sonra) == 1 and not P[P[z[-1]].sonra[0]].kavsak and P[z[-1]].sonra[0] not in z:
            z.append(P[z[-1]].sonra[0])
        gor |= set(z)
        son = P[z[-1]]
        a = next((J[q] for q in p.once if q in J), None) or ("U", round(float(p.xy[0][0])), round(float(p.xy[0][1])))
        b = next((J[q] for q in son.sonra if q in J), None) or ("U", round(float(son.xy[-1][0])), round(float(son.xy[-1][1])))
        Z.append((z, a, b))
    return Z


def grafa(h, A, B):
    """-> (G sozlugu, bas, hedef). A: kamyonun baslangici, B: hedef pozu. A'nin 3 m gerisine ve B'ye dugum eklenir (Kuzey'in surucusu kavsaktan kavsaga gider)."""
    P, Z = h.parcalar, _zincirler(h)
    C = []
    for z, a, b in Z:
        xy = np.vstack([P[q].xy for q in z])
        xy = xy[np.r_[True, np.hypot(*np.diff(xy, axis=0).T) > 0.05]]
        C.append((xy, a, b, float(np.median([P[q].gen for q in z]))))
    yol, kul = [], set()
    for i, (xy, a, b, g) in enumerate(C):                          # karsi yonuyle eslestir
        if i in kul or len(xy) < 2:
            continue
        o, en = xy[len(xy) // 2], None
        t = xy[min(len(xy) // 2 + 1, len(xy) - 1)] - xy[max(len(xy) // 2 - 1, 0)]
        for j, (x2, a2, b2, g2) in enumerate(C):
            if j <= i or j in kul or len(x2) < 2:
                continue
            d = np.hypot(*(x2 - o).T)
            k = int(d.argmin())
            t2 = x2[min(k + 1, len(x2) - 1)] - x2[max(k - 1, 0)]
            if d[k] < 5.0 and t @ t2 < -0.9 * np.hypot(*t) * np.hypot(*t2) and abs(len(x2) - len(xy)) < 12 and (en is None or d[k] < en[0]):
                en = (d[k], j, g2)
        kul.add(i)
        if en is None:
            yol.append([xy, a, b, g, False])
            continue
        kul.add(en[1])
        yol.append([_saga(xy, -g / 2), a, b, g + en[2], True])
    uc = {}
    for xy, a, b, *_ in yol:
        n = min(4, len(xy) - 1)
        for u, p, q in ((a, xy[0], xy[n]), (b, xy[-1], xy[-1 - n])):
            uc.setdefault(u, []).append((p, (q - p) / max(np.hypot(*(q - p)), 1e-6)))
    # ucu aciksa ve ayni yerde baska acik uc varsa birlestir (kavsaksiz birlesen yollar)
    anahtar, es = list(uc), {}
    for i, u in enumerate(anahtar):
        es[u] = next((w for w in anahtar[:i] if u[0] == "U" and w[0] == "U" and np.hypot(*(uc[u][0][0] - uc[w][0][0])) < 5.0), u)
    birlesik = {}
    for u in anahtar:
        birlesik.setdefault(es[u], []).extend(uc[u])
    no, dug = {u: i for i, u in enumerate(birlesik)}, {}
    for u, L in birlesik.items():                                  # dugum: yol uzantilarinin kesistigi yer (en kucuk kareler; Kuzey'in carla_kosu.harita_oku yontemi)
        o = np.mean([p for p, _ in L], 0)
        M, v = 0.02 * np.eye(2), 0.02 * o
        for p, d in L:
            q = np.eye(2) - np.outer(d, d)
            M, v = M + q, v + q @ p
        x = np.linalg.solve(M, v)
        dug[no[u]] = x if np.hypot(*(x - o)) < 12 else o
    K = []
    for xy, a, b, g, cift in yol:
        u, v = no[es[a]], no[es[b]]
        c = np.vstack([dug[u], xy[2:-2] if len(xy) > 8 else xy, dug[v]])
        K.append([u, v, g, LineString(c), cift])

    def bol(x, y, a):
        """(x,y) noktasindan gecen yolu bul. -> (K sirasi, s)"""
        from shapely.geometry import Point
        L = []
        for i, (u, v, g, c, cift) in enumerate(K):
            s = c.project(Point(x, y))
            p, q = c.interpolate(max(s - 1, 0)), c.interpolate(min(s + 1, c.length))
            d = c.distance(Point(x, y)) + 5 * (1 - abs(math.cos(math.atan2(q.y - p.y, q.x - p.x) - a)))
            L.append((d, i, s))
        return min(L)

    n = len(dug)
    d, i, s = bol(A[0] - 3 * math.cos(A[2]), A[1] - 3 * math.sin(A[2]), A[2])
    u, v, g, c, cift = K.pop(i)
    p = c.interpolate(s)
    dug[n] = np.array([p.x, p.y])
    K += [[u, n, g, substring(c, 0, s), cift], [n, v, g, substring(c, s, c.length), cift]]
    d2, i, s = bol(B[0], B[1], B[2])
    u, v, g, c, cift = K.pop(i)
    p = c.interpolate(s)
    dug[n + 1] = np.array([p.x, p.y])
    E = []
    for a, b, g_, c_, ci in K:
        E.append([a, b, round(g_, 2), c_])
        if ci:
            E.append([b, a, round(g_, 2), LineString(list(c_.coords)[::-1])])
    # hedef: iki koldan da B'nin 5 m otesine kadar uzanan kenar (surucu cizginin sonuna 5 m kala durur). Yol B'den oteye baska yere baglanmaz: oradan gecen her rota zaten B'dedir.
    E.append([u, n + 1, round(g, 2), substring(c, 0, min(s + 5, c.length))])
    if cift:
        E.append([v, n + 1, round(g, 2), LineString(list(substring(c, max(s - 5, 0), c.length).coords)[::-1])])
    G = {"nodes": {str(k): [float(q[0]), float(q[1])] for k, q in dug.items()}, "edges": [[a, b, w, e.wkt] for a, b, w, e in E if e.length > 0.5]}
    return G, n, n + 1, (round(d, 2), round(d2, 2))
