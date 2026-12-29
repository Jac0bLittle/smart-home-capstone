#!/usr/bin/env bash
cd ~/phase_b_mango
export TB_HOST=192.168.0.10 TB_PASS="$(grep ^tester= ~/.mqtt_passwords | cut -d= -f2-)"
LT=~/smart-home-proto/testbench/latency_test.py
for n in climate alarm lighting; do echo "== single $n"; python3 $LT --node $n --count 200 --csv b3_single_$n.csv; done
echo "== concurrent"
for n in climate alarm lighting; do python3 $LT --node $n --count 200 --csv b3_concurrent_$n.csv > b3_concurrent_$n.out 2>&1 & done
wait
for n in climate alarm lighting; do echo "-- $n"; cat b3_concurrent_$n.out; done
echo "== solar (virtual)"; python3 $LT --node solar --count 200 --csv b3_virtual_solar.csv
echo B3_DONE
