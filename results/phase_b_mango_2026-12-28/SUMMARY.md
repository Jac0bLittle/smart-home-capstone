# Phase B rerun on the GL.iNet Mango router, 2026-12-28 (3 real ESP32 boards and the virtual solar node)

Same method and scripts as `results/phase_b_2026-12-14`, with one change: the router is a GL.iNet
GL-MT300N-V2 "Mango" in place of the TP-Link Archer AX10. The Mango copies the AX10's network:
LAN 192.168.0.1/24, DHCP pool .10 to .199, hidden 2.4 GHz SSID SmartHomePrivate, WPA2-PSK,
802.11b/g/n, 20 MHz, channel 6, max TX power, no WAN uplink. The hub is on the Mango's LAN port by
Ethernet at 192.168.0.10. The Mango's WAN port was switched to LAN for the laptop. The boards and their
firmware are the same as Dec 14 (see `boards.csv`), on the bench next to the Mango, on wall USB power.
Solar runs as the virtual node on the Pi (the no-Wi-Fi reference, left out of the Wi-Fi statistics).

All times are the hub's clock. It was not NTP-synced (no internet on the Mango) and ran about 13 s
behind the laptop. Every duration below is measured on one clock, so the offset does not affect them.

## Bring-up and checks
- Services running: mosquitto, nodered, smarthome-logger, smarthome-alerter, smarthome-voice,
  smarthome-solar-sim. smarthome-energy is disabled (unchanged).
- Hub: SoC 36.7 °C, throttled=0x0, 532 MB used of 4 GB, 10 min after boot.
- RSSI: climate -7, alarm -12, lighting -4 dBm (boards about 0.5 m from the Mango).
- system_check: 50/50 passed (`system_check_mango_20261228.csv`).
- acl_test: 27/27 passed, including the voice login (`acl_test_20261228_204845.csv`).

## B3 latency (200 pings each, 0.5 s apart, round-trip time in ms)
| Run | Node | min | median | p95 | max | loss |
|---|---|---|---|---|---|---|
| single | climate | 9.8 | 18.7 | 42.9 | 97.5 | 0 % |
| single | alarm | 9.9 | 15.6 | 31.6 | 310.9 | 0 % |
| single | lighting | 10.3 | 19.8 | 38.0 | 650.0 | 0 % |
| all 3 at once | climate | 10.2 | 19.0 | 42.0 | 102.3 | 0 % |
| all 3 at once | alarm | 9.8 | 17.8 | 38.2 | 55.0 | 0 % |
| all 3 at once | lighting | 10.5 | 19.0 | 35.6 | 539.8 | 0 % |
| reference | solar (virtual, no Wi-Fi) | 0.4 | 1.4 | 2.4 | 2.6 | 0 % |

Compared with the AX10 (Dec 14), medians are 1.6 to 5 ms higher, p95 is similar, and there are a few
rare spikes (310, 540, 650 ms) on single samples. 0 of 1,400 pings were lost. The bench is in an
apartment complex with many 2.4 GHz networks in range (at least 20 seen from the laptop), which is the
likely cause of the spikes.

## B4 reconnect (reconnect_watch.py on the Pi, run against localhost)
| Outage | Events | Broker-seen offline (s) min / median / p95 / max | Node reconnect_ms min / median / p95 / max | Failed to return |
|---|---|---|---|---|
| Mosquitto restart | 10 (x3 boards) | 2.03 / 2.06 / 2.09 / 2.10 | 2048 / 2079 / 2126 / 2141 | none |
| Node socket drop (cmd/sim drop) | 30 (10 per board) | 0.02 / 0.04 / 0.07 / 0.08 | 42 / 78 / 112 / 166 | none |
| Router power cycle (off 5 s) | 10 (x3 boards) | 104.3 / 114.2 / 130.4 / 130.5 | 112,082 / 125,066 / 142,533 / 142,552 | none |

- n = 30 for every row. All 30 Mosquitto-restart reconnects were captured this time (Dec 14: 29).
- Router cycles: the Mango was unplugged by hand on a cue. The laptop's Ethernet link to the Mango
  confirmed each unplug, and the cue to replug was sent 5 s after the link dropped. All 10 cycles are
  valid, with none excluded.
- Router-cycle times are dominated by the Mango's boot time. After power-on, its switch ports come up
  in about 15 s (the Pi's link flaps a few times while it boots), but its Wi-Fi takes about 2 min. The
  boards reconnected within 0.25 s of each other in 6 of 10 cycles and up to 12.5 s apart in the
  other 4 (Dec 14 AX10: within about 0.1 s every time). Node reconnect is about 39 s slower
  than with the AX10 (median 125.1 s vs 85.9 s).
- "Broker-seen offline" starts when the broker times the node out (keep-alive 15 s, so about 20 s after
  the power cut), as on Dec 14. The true outage is longer by that amount.
- Unlike Dec 14, the virtual solar node did not drop during the router cycles. The Pi kept 192.168.0.10
  through the short link loss, so its localhost-side connection stayed up.
- "action -> back ONLINE" in `b4_analyze.out` includes the time it took to react to the unplug cue
  (8 to 119 s), so it is not a router measure. Use the two columns above.

## Voice service state during these runs
smarthome-voice ran the Dec 16 acceptance build (0.85 wake-word confidence rule, persistent mic and
recognizer) plus the Dec 17 change that keeps misses silent. Each Mosquitto restart also restarts the
voice service (it Requires mosquitto). Movie audio was already playing at the SP92 during B4: 37 ignored
utterances in 5 min (about 74 per 10 min, Dec 15 averaged about 70) and 0 mic overflows.

Files: b3_*.csv / *.out, b4_actions.csv, reconnect_b4.csv / .out, b4_analyze.py / .out,
system_check_mango_20261228.csv, acl_test_20261228_204845.csv, boards.csv, b3.sh, b4ab.sh.
