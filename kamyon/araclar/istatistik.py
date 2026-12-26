"""Guven araliklari (hepsi %95)."""
import math
import numpy as np


def wilson(k, n, z=1.96):
    if not n:
        return 0.0, 1.0
    p, m = k / n, 1 + z * z / n
    o, y = (p + z * z / (2 * n)) / m, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / m
    return max(0.0, o - y), min(1.0, o + y)


def oran(k, n):
    a, b = wilson(k, n)
    return "%d/%d = %%%.1f (%%%.1f–%.1f)" % (k, n, 100 * k / n, 100 * a, 100 * b)


def sifir_ust(n):
    """n denemede hic olmayan olayin olasiligi icin %95 ust sinir."""
    return 1 - 0.05 ** (1 / n)


def ortalama_ga(d, tur=4000, tohum=0, f=np.mean):
    """Eslestirilmis farklarin ortalamasi (ya da f) ve onyukleme (bootstrap) araligi."""
    d = np.asarray(d, float)
    r = np.random.default_rng(tohum)
    b = np.array([f(d[r.integers(0, len(d), len(d))]) for _ in range(tur)])
    return float(f(d)), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


import faulthandler
import signal
faulthandler.register(signal.SIGUSR1)          # takilan sureci gormek icin: kill -USR1 <pid>


def topla(havuz, f, is_):
    """Sirayi koruyarak kosar; basarisizlari ve ilerlemeyi aninda yazar (uzun kosuda nerede oldugu gorulsun)."""
    import time
    from concurrent.futures import as_completed
    t, F = time.time(), {}
    for i, a in enumerate(is_):
        F[havuz.submit(f, a)] = i
    R = [None] * len(is_)
    for n, q in enumerate(as_completed(F), 1):
        r = R[F[q]] = q.result()
        if not r.get("vardi", 1):
            print("  [%d/%d %.0f sn] KALDI %s | %s | tasma %s | %s" % (n, len(is_), time.time() - t, is_[F[q]], r.get("bitis"), r.get("en_cok_tasma_m"), str(r.get("olaylar"))[:260]), flush=True)
        elif n % 100 == 0:
            print("  [%d/%d %.0f sn]" % (n, len(is_), time.time() - t), flush=True)
    return R
