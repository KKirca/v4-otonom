#!/bin/bash
# Asama 11: buyuk kamyon.   bash sim_carla/sinav11.sh gelistirme | sinav <kacinci> <ilk tohum>
cd "$(dirname "$0")/.."
if [ "$1" = sinav ]; then E="--sinav $2"; T=$3; N="10 10 5"; else E=""; T=0; N="6 6 4"; fi
set -- $N
for a in "S1 $T $1" "S2 $T $2" "S3 $T $3"; do timeout 3000 bash sim_carla/nobetci.sh -m sim_carla.sinav $a $E --ayar TUR2 --konum sabit:0.6:acik --kamyon vehicle.carlamotors.european_hgv --dosya buyuk_kamyon_carla --port ${PORT:-2000}; done
echo "SINAV11 BITTI"
