#!/usr/bin/env bash
cd ~/phase_b
export TB_HOST=192.168.0.10 TB_PASS="$(grep ^tester= ~/.mqtt_passwords | cut -d= -f2-)"
for n in climate alarm lighting; do python3 ~/smart-home-proto/testbench/latency_test.py --node $n --count 200 --csv b3_concurrent_$n.csv > b3_concurrent_$n.out 2>&1 & done
wait; for n in climate alarm lighting; do echo "-- $n"; cat b3_concurrent_$n.out; done; echo B3C_DONE
