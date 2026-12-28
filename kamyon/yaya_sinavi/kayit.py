"""Sonuc satirlari: her kosu biter bitmez diske yazilir, yarida kalan sinav yalniz eksik satirlarla surer. Final tohumlarinin kilidi de burada."""
import csv
import io
import os
import sys

FINAL = 70000
ACIK = False                                                    # yalniz final_ac() acar


def tohum_denetle(tohum):
    """Gelistirmede yalniz 0-99; 70000+ yalniz finalde."""
    if not (0 <= tohum < 100 or (ACIK and FINAL <= tohum < FINAL + 100)):
        raise SystemExit("Tohum %s kosulmaz: gelistirme 0-99; %d+ yalniz final.sh ile." % (tohum, FINAL))


def final_ac():
    """Final yalniz final.sh'nin denetiminden sonra kosulur (temiz klasor, push edilmis HEAD)."""
    global ACIK
    if not os.environ.get("YAYA_FINAL_HEAD"):
        sys.exit("Final yalniz:  bash yaya_sinavi/final.sh hafif | carla")
    ACIK = True


def oku(yol, alan):
    """Yazilmis satirlar. Yarim kalmis son satir (satir sonu yok) sonuc sayilmaz, dosyadan kesilir."""
    if not os.path.exists(yol):
        return []
    b = open(yol, "rb").read()
    if b and not b.endswith(b"\n"):
        n = b.rfind(b"\n") + 1
        print("UYARI: %s sonunda yarim satir vardi, kesildi: %r" % (yol, b[n:]), flush=True)
        with open(yol, "r+b") as f:
            f.truncate(n)
        b = b[:n]
    R = list(csv.DictReader(io.StringIO(b.decode("utf-8"), newline="")))
    if b and next(csv.reader(io.StringIO(b.decode("utf-8")))) != alan:
        sys.exit("%s baska sutunlarla yazilmis; surdurulemez." % yol)
    return R


def ekle(yol, alan, r):
    """Tek satir, tek yazma, diske zorlanir. Metindeki satir sonlari bosluga cevrilir ki her kosu tek satir olsun."""
    s = io.StringIO(newline="")
    w = csv.DictWriter(s, alan, lineterminator="\n")
    if not os.path.exists(yol) or os.path.getsize(yol) == 0:
        w.writeheader()
    w.writerow({k: " ".join(v.split()) if isinstance(v, str) else v for k, v in r.items()})
    ekle_metin(yol, s.getvalue())


def ekle_metin(yol, metin):
    with open(yol, "ab") as f:
        f.write(metin.encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())
