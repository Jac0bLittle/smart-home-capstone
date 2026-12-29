# Far-side latency on the Mango router (Dec 29, 10:49–10:56 EST)

Same method as B3: `latency_test.py`, 200 pings per board at 0.5 s, QoS 1, run on the hub. Each board alone, then all three at once.
Boards on wall USB chargers at three spots in an apartment under 800 sq ft. The Mango, the Pi and the bench are in the bedroom near the middle.
RSSI comes from the passive monitor (`tele/rssi_dbm`, about 1/min, 10:48–10:57). The false-wake movie run kept playing throughout.

| Board | Spot | Walls | Distance | RSSI dBm (median, range) | Alone: median / p95 / max ms | All 3: median / p95 / max ms | >200 ms (alone / all 3) | Lost |
|---|---|---|---|---|---|---|---|---|
| lighting | place 1 | 0 | ~6–7 ft | -56 (-61 to -51) | 24.2 / 369.1 / 1771.4 | 31.1 / 281.6 / 1439.9 | 13 / 11 | 0 / 400 |
| alarm | place 2 | 1 | 10–15 ft | -69 (-73 to -62) | 33.8 / 455.9 / 2212.2 | 31.4 / 122.8 / 567.2 | 19 / 9 | 0 / 400 |
| climate | place 3, bathroom | 2 | ~20 ft | -64 (-65 to -63) | 24.9 / 61.3 / 751.2 | 30.6 / 74.4 / 598.1 | 2 / 1 | 0 / 400 |

- 0 of 1,200 pings lost. Medians stay at 24–34 ms everywhere, against 15.6–19.8 ms next to the router (Dec 28 B3).
- The tail is much heavier than at the bench: p95 61–456 ms, with single spikes up to 2.2 s. Spikes don't follow wall count or distance.
  The bathroom board (2 walls) had the steadiest link (RSSI -63 to -65) and the fewest spikes. The 1-wall board had the weakest and most variable RSSI and the most spikes.
  Antenna orientation and placement matter more than distance at this scale. The daytime 2.4 GHz congestion in the complex (20+ networks seen) likely adds to it.
- Nov 18 far-side reference (AX10 router, one board across the apartment, 1 s pings): median 21.5 ms, p95 43.5 ms, max 91.0 ms at -58 dBm.
- Move window for the 24 h uptime log: 10:42:05 (moving) to the return (see annotations.csv in the false-wake run). The boards' offline/online events in that window are deliberate.
