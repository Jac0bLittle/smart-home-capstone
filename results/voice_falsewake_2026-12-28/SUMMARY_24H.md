# False-wake soak on the Mango, exactly 24 h of playback

Real time Dec 28 23:28:11 to Dec 30 00:13:27 EST, minus the pause 17:47:24-18:32:40 (0:45:16) for the voice tests. Hub timestamps corrected +13 s.

**False wakes: 52 in 24.00 h = 2.17/h** (target <= 1/h: FAIL). Results: {'retry': 24, 'rejected': 28}.

**Commands executed from film audio: 0**; voice cmd messages to boards: 0.
Wakes during the pause (the deliberate voice tests): 33.

| # | Film | Played (h) | Wakes | Wakes/h | Ran |
|---|---|---|---|---|---|
| 1 | You Can See Everything | 2.91 | 12 | 4.1 | 0 |
| 2 | Brokeback Mountain | 2.24 | 5 | 2.2 | 0 |
| 3 | Primetime | 1.83 | 7 | 3.8 | 0 |
| 4 | Thank You For Smoking | 1.54 | 6 | 3.9 | 0 |
| 5 | The Princess Bride | 1.64 | 1 | 0.6 | 0 |
| 6 | 2001: A Space Odyssey | 2.48 | 4 | 1.6 | 0 |
| 7 | Bugonia | 1.97 | 3 | 1.5 | 0 |
| 8 | Call Me By Your Name | 2.20 | 4 | 1.8 | 0 |
| 9 | Eyes Wide Shut | 2.65 | 2 | 0.8 | 0 |
| 10 | mother! | 2.02 | 4 | 2.0 | 0 |
| 11 | I Saw the TV Glow | 1.67 | 1 | 0.6 | 0 |
| 12 | Fantastic Mr. Fox (partial) | 0.85 | 3 | 3.5 | 0 |

Wakes per playback hour: 4 5 3 4 1 3 4 6 0 1 0 3 2 1 1 3 1 0 1 2 3 0 1 3
Hours with 0 wakes: 4/24; hours over 1: 13/24; max in one hour: 6.

## Boards (1 ping per board per minute; far-side move window excluded)

Offline events outside the move window: 0. (During the planned move: 6, expected.)

| Board | Pings | Lost | Median ms | p95 ms | Max ms |
|---|---|---|---|---|---|
| climate | 1464 | 0 | 17.9 | 44.2 | 724.8 |
| alarm | 1464 | 0 | 21.1 | 57.3 | 1497.0 |
| lighting | 1464 | 0 | 25.9 | 61.3 | 1602.6 |
| all | 4392 | 0 | 21.3 | 54.5 | 1602.6 |

## Hub

Voice service PID(s) ['14696'] (no restarts if one); CPU % of one core median 5.0, p95 5.4, max 5.9 (1481 min samples); RSS 213-214 MB.
CPU temperature 37.3-43.3 C (median 41.1); throttle flags seen ['0x0']; memory used 529-609 MB (1485 samples).

## Notes

- Made by `testbench/voice/analyze_falsewake_24h.py`. The logger's own `summary.txt` covers the whole 24.76 h
  logging span including the pause and the deliberate voice tests, so its 3.43/h is not the soak result.
- Its "cmd messages 5711" are almost all the passive monitor's 1/min pings and publish_all requests; the analysis
  counts only real voice commands to boards (0 during playback).
- "rejected" = a refused unsafe request (spoken refusal); "retry" = "Sorry, say that again." Neither changes any device.
- Dec 15, old voice code, same first film: 100 wakes in 10.19 h (9.8/h). This run: 2.17/h, and 0 commands executed.
- The voice tests during the pause are in `results/voice_timing_2026-12-29/`.
