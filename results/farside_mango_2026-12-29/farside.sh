#!/usr/bin/env bash
# Far-side latency on the Mango, Dec 29: same method as B3 (200 pings, 0.5 s, QoS 1), boards at 3 placements.
cd ~/farside_mango
export TB_HOST=192.168.0.10 TB_PASS="$(grep ^tester= ~/.mqtt_passwords | cut -d= -f2-)"
LT=~/smart-home-proto/testbench/latency_test.py
echo "start $(date -Iseconds)"
for n in lighting alarm climate; do echo "== single $n $(date +%T)"; python3 $LT --node $n --count 200 --csv fs_single_$n.csv; done
echo "== concurrent $(date +%T)"
for n in climate alarm lighting; do python3 $LT --node $n --count 200 --csv fs_concurrent_$n.csv > fs_concurrent_$n.out 2>&1 & done
wait
for n in climate alarm lighting; do echo "-- $n"; cat fs_concurrent_$n.out; done
echo "FS_DONE $(date -Iseconds)"
