# Figure captions and methods (draft for the IEEE paper)

All numbers come from `make_figures.py` run on the Dec 13-14 2026 data and match
`../phase_b_2026-12-14/SUMMARY.md`. Figures are 3.5 in wide (single column), vector PDF
plus 300 dpi PNG, grayscale-safe.

## Fig. `fig_latency_cdf`

Cumulative distribution of MQTT round-trip time between the hub and each ESP32 node:
median 14.0-14.8 ms with one node active and 14.5-17.0 ms with all three active at once
(p95 ≤ 48.7 ms, 0 % loss in 1,200 pings), against 1.3 ms for a virtual node on the hub
itself with no Wi-Fi.

## Fig. `fig_reconnect`

Time for each node to reconnect after three kinds of outage: a dropped node socket
(median 64.5 ms, n = 30), a broker restart (median 2.07 s, n = 29) and a router power
cycle (median 85.9 s, n = 30, dominated by the router's own boot); all 90 node
recoveries happened on their own.

Caption note (not on the plot): one further router cycle was excluded because the
router was unplugged a second time during its boot; the nodes still recovered on their
own after 140.8 s, and an extra cycle replaced it. One broker-restart sample is missing
because the lighting node reconnected before the test monitor had resubscribed; its
retained status showed it online about 1.9 s after the restart.

## Fig. `fig_hub_soak`

Raspberry Pi 5 hub during a 29.6 h soak with all hub services and four nodes running:
SoC temperature stayed between 28.5 and 41.7 °C with no throttling, and memory use stayed
between 358 and 399 MB with a trend of +0.3 MB/h.

## Table `table_results`

Measured performance of the prototype (`table_results.tex`, `table_results.csv`).
P95 is the nearest-rank 95th percentile.

## Methods (to adapt)

The hub is a Raspberry Pi 5 (4 GB, Raspberry Pi OS) running the Mosquitto MQTT broker
with a separate login and topic access list per device, a logging service, an alert
service and a Node-RED dashboard. Three ESP32-WROOM-32 boards (ESP32-D0WD-V3 rev 3.1)
run the climate, alarm and lighting firmware; the solar node runs the same firmware
compiled for Linux on the hub ("virtual node"), which also serves as a no-Wi-Fi
latency reference. The boards were on a bench near a TP-Link Archer AX10 router
(RSSI −20 to −30 dBm) with simulated sensor inputs. Latency: 200 MQTT QoS 1 ping/pong
exchanges per node, 0.5 s apart, first one node at a time and then all three at once.
Reconnect: 10 broker restarts, 10 forced socket drops per node and 10 valid router power
cycles (power off for 5 s), timed by each node's own reconnect counter and by the
broker-side online/offline status. Soak: one sample per minute of the hub's SoC
temperature, throttle flags and memory use for 29.6 h (1,776 samples) starting Dec 13
2026. A functional check (50 checks) and an access-control test (21 checks) passed
before and after these runs. Tests ran on Dec 13-14 2026.
