#!/bin/bash
# Gosterim.   bash goster.sh         testler + hafif simulatorde 4 video (yaklasik 2 dakika; CARLA gerekmez)
#             bash goster.sh panel   tarayicida panel: ornek yolculuklari oynatir (yalniz bu bilgisayarda, internetsiz)
#             bash goster.sh carla   CARLA'yi acar, S3 yolculugunu (kapali yol, yeni rota) surer, iki kamerayla video yazar, CARLA'yi kapatir
cd "$(dirname "$0")"
if [ "$1" = panel ]; then
  ls panel/kayitlar/*.json > /dev/null 2>&1 || ./py -m araclar.kayit
  exec ./py -m panel.sunucu "${@:2}"
elif [ "$1" = carla ]; then
  bash sim_carla/nobetci.sh -m sim_carla.sinav S3 1002 1 --sinav 1 --video 2>&1 | grep -v WARNING
  kill "$(cat logs/carla.pid)"; ls -la videolar/S3_carla_1002_*.mp4
else
  ./py -m pytest -q 2>&1 | tail -1
  ./py -m araclar.goster
fi
