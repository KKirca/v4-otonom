"""Tur 5, d: Kuzey'in CARLA yaya koşucusunu (yaya_sinavi/carla_kos.py, değiştirilmez) istenen ayarla çalıştırır; o dosyada ayar T4 olarak sabittir.

  ./py -m sim_carla.yaya T5 yatan 0 12 --cikti carla_t5       (yalnız geliştirme tohumları, 0-99)
"""
import sys
from beyin import ayar as AY


def main():
    ad = sys.argv.pop(1)
    if any(q.startswith("--f") for q in sys.argv):
        sys.exit("Bu sarmalayıcı yalnız geliştirme tohumları içindir.")
    AY.T4 = getattr(AY, ad)
    from yaya_sinavi import carla_kos
    carla_kos.main()


if __name__ == "__main__":
    main()
