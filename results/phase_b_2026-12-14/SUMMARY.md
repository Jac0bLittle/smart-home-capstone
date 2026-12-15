# Phase B results, 2026-12-14 (3 real ESP32 boards and the virtual solar node)

Boards: climate COM7 (8c:94:df:f3:01:18), alarm COM8 (b4:a6:4a:77:60:3c),
lighting COM9 (4c:eb:d6:35:3e:64). Solar runs as a virtual node on the Pi (it is
the no-Wi-Fi reference and is left out of the Wi-Fi statistics). All three boards
sit on the bench near the router. Firmware: SIM_INPUTS=1, no sensors wired.

## B2 bring-up
- All 3 boards uploaded with no BOOT press, so the 10 uF EN capacitor works.
- Boot to MQTT connected: 583 / 588 / 586 ms.
- RSSI: -30 / -24 / -20 dBm.
- system_check: 50/50 passed.

## B3 latency (200 pings each, 0.5 s apart, round-trip time in ms)
| Run | Node | min | median | p95 | max | loss |
|---|---|---|---|---|---|---|
| single | climate | 9.5 | 14.0 | 34.9 | 53.2 | 0 % |
| single | alarm | 9.6 | 14.0 | 28.1 | 82.5 | 0 % |
| single | lighting | 10.1 | 14.8 | 34.5 | 109.5 | 0 % |
| all 3 at once | climate | 9.8 | 14.5 | 45.1 | 65.8 | 0 % |
| all 3 at once | alarm | 9.5 | 15.4 | 38.7 | 83.0 | 0 % |
| all 3 at once | lighting | 10.2 | 17.0 | 48.7 | 165.6 | 0 % |
| reference | solar (virtual, no Wi-Fi) | 0.3 | 1.3 | 2.2 | 2.4 | 0 % |

The first "all 3 at once" run got no pongs. latency_test.py named its MQTT client
`latency-<unix second>`, so the three copies started in the same second shared one
client ID and kept knocking each other off the broker. Fixed: the ID is now
`latency-<node>-<pid>`. The table shows the rerun.

## B4 reconnect (reconnect_watch.py on the Pi, run against localhost)
| Outage | Events | Broker-seen offline (s) min / median / max | Node reconnect_ms min / median / max | Failed to return |
|---|---|---|---|---|
| Mosquitto restart | 10 (x3 boards) | 1.0 / 2.05 / 2.1 | 2051 / 2073 / 2128 | none |
| Node socket drop (cmd/sim drop) | 30 (10 per board) | 0.02 / 0.03 / 0.08 | 42 / 64.5 / 98 | none |
| Router power cycle (off 5 s) | 10 valid (x3 boards) | 66.5 / 74.1 / 79.7 | 73,855 / 85,873 / 93,574 | none |

- Router cycle 4 is excluded. The router was unplugged again during boot, by
  mistake. The boards still came back by themselves after 140.8 s. An extra cycle
  (11) replaced it.
- Router-cycle times are dominated by the AX10 boot time (about 70-90 s). The boards
  reconnected within about 0.1 s of each other every time.
- Mosquitto restart: one lighting reconnect (run 8) beat the watcher's own
  resubscribe, so its reconnect_ms was not captured (n=29). Its retained status
  showed it online about 1.9 s after the restart.
- The virtual solar node on the Pi also dropped during each router cycle (it
  connects to 192.168.0.10, which goes away while the Pi's Ethernet link is down).
  It came back each time (about 78-94 s; 142 s in the invalid cycle). The hub
  services use localhost and were not affected.

Files: b3_*.csv / *.out, b4_actions.csv, reconnect_b4.csv, b4_analyze.py,
system_check_phaseb_20261214.csv, boards.csv.
