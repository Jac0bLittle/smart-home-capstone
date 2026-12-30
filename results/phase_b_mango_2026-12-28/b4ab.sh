#!/usr/bin/env bash
cd ~/phase_b_mango
P="$(grep ^tester= ~/.mqtt_passwords | cut -d= -f2-)"
act() { echo "$(date +%H:%M:%S.%3N),$1,$2" >> b4_actions.csv; }
echo "time,type,target" > b4_actions.csv
for i in $(seq 1 10); do act mosquitto_restart "run$i"; sudo systemctl restart mosquitto; sleep 20; done
echo B4A_DONE
sleep 5
for i in $(seq 1 10); do for n in climate alarm lighting; do
  act node_drop "$n run$i"
  mosquitto_pub -h localhost -u tester -P "$P" -t home/$n/node1/cmd/sim -m drop -q 1
  sleep 20
done; done
echo B4B_DONE
