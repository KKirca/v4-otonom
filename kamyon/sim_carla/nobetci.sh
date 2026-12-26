#!/bin/bash
# Bir CARLA kosusunu korur: sunucu yoksa acar; kosu sunucu hatasiyla (kod 3) biterse sunucuyu kapatip yeniden acar ve kaldigi yerden surer. En cok 5 kez.
#   bash sim_carla/nobetci.sh -m sim_carla.sinav S1 1000 10 --sinav 1
cd "$(dirname "$0")/.."
P=${PORT:-2000}; AD=carla; [ "$P" != 2000 ] && AD=carla_$P; PD=logs/$AD.pid      # PORT=2010 ile ikinci sunucu
oldur() { local p; p=$(cat $PD 2>/dev/null); [ -n "$p" ] && tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null | grep -aq CarlaUE4 && { kill $p; sleep 6; kill -9 $p 2>/dev/null; sleep 2; }; }
canli() { kill -0 "$(cat $PD 2>/dev/null)" 2>/dev/null || pgrep -u "$USER" -f "CarlaUE4-Linux-Shipping.*-carla-rpc-port=$P" > /dev/null || return 1; timeout 60 ./py -c "import carla; c=carla.Client('127.0.0.1',$P); c.set_timeout(50); c.get_server_version()" 2>/dev/null; }
for n in 1 2 3 4 5 6; do
  if ! canli; then
    oldur
    bash sim_carla/baslat.sh $P; sleep 15
  fi
  NOBET_DENEME=$n ./py "$@"; kod=$?
  [ $kod -ne 3 ] && exit $kod
  echo "NOBETCI: sunucu hatasi, yeniden acma $n / 5"
  oldur
done
exit 3
