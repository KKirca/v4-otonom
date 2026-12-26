#!/bin/bash
# Tur 3: birlesik beyin CARLA'da.   bash sim_carla/sinav_tur3.sh gelistirme | sinav <kacinci> <ilk tohum>      Buyuk kamyon (7,94 x 2,89 m), 0,6 m sabit konum hatasi
cd "$(dirname "$0")/.."
if [ "$1" = sinav ]; then E="--sinav $2"; T=$3; N="5 5 5"; else E=""; T=0; N="2 2 2"; fi
set -- $N
for a in "S1 $T $1" "S2 $T $2" "S3 $T $3"; do timeout 3000 bash sim_carla/nobetci.sh -m sim_carla.sinav $a $E --ayar ${AYAR:-SAKIN} --konum sabit:0.6:acik --kamyon vehicle.carlamotors.european_hgv --dosya ${DOSYA:-birlesik_carla} --port ${PORT:-2000}; done
echo "SINAV TUR3 BITTI"
