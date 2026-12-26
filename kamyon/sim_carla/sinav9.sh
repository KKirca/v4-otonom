#!/bin/bash
# Asama 9 CARLA sinavi. $1: acik (port 2000) ya da kapali (port 2010)
cd "$(dirname "$0")/.."
export SAYI=${2:-1}
T=${3:-2000}; AYAR=${4:-TUR1}      # ilk tohum, ayar
for a in "S1 $T 10" "S2 $T 10" "S3 $T 5"; do timeout 2400 bash sim_carla/nobetci.sh -m sim_carla.sinav $a --sinav $SAYI --ayar $AYAR --konum sabit:0.6:$1 --port ${PORT:-2000}; done
echo "SINAV9 $1 BITTI"
