#!/bin/bash
# FINAL yaya sinavi: tohum 70000+, YALNIZ BIR KEZ, Yusuf'un duzeltmesinden sonra. Tek komut:   bash yaya_sinavi/final.sh
# Once hafif simulator (T4 ve kuzey). CARLA sunucusu 2000 portunda aciksa CARLA da kosulur; degilse atlandigi yazilir.
cd "$(dirname "$0")/.." || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
./py -m yaya_sinavi.kos --final || exit 1
if timeout 30 ./py -c "import carla; c=carla.Client('127.0.0.1',2000); c.set_timeout(20); c.get_server_version()" 2>/dev/null; then
  ./py -m yaya_sinavi.carla_kos --final
else
  echo "CARLA sunucusu acik degil: CARLA bolumu ATLANDI. Sunucuyu acip:  ./py -m yaya_sinavi.carla_kos --final"
fi
