#!/bin/bash
# CARLA sunucusunu ayri surec olarak acar.   bash sim_carla/baslat.sh [port] [ek secenekler]     PID: logs/carla.pid (2000) ya da logs/carla_<port>.pid
cd "$(dirname "$0")/.."
PORT=${1:-2000}; shift
AD=carla; [ "$PORT" != 2000 ] && AD=carla_$PORT
setsid nohup env -u PYTHONPATH ~/carla-0.9.16/CarlaUE4.sh -RenderOffScreen -quality-level=${KALITE:-Low} -carla-rpc-port=$PORT "$@" > logs/$AD.log 2>&1 < /dev/null &
sleep 3
pgrep -u "$USER" -f "CarlaUE4-Linux-Shipping.*-carla-rpc-port=$PORT" | head -1 > logs/$AD.pid
echo "CARLA $PORT PID $(cat logs/$AD.pid)"
