# Voice timing and voice-over-movie checks, Dec 29 2026 (Mango network)

Both ran during the false-wake soak's pause (17:47:24-18:32:40 EST), so they are not part of the false-wake hours.
Jacob at about 1 m from the SP92 mic, same voice service as the soak (PID 14696, `--wake vosk --live --speak`).
Timing comes from the voice journal (`journalctl -o short-iso-precise`) and a millisecond MQTT logger on the hub
(`voice_timing_log.py` -> `mqtt_ms.csv`). Board states were snapshotted first (`state_before.csv`) and restored after.

## Test 1: timing, quiet room (18:25:20-18:26:33)

10/10 right on the first try, all wake-word confidences 1.00, no retries, nothing wrong ran (`test1_timing.csv`).

| Measure | ESP32 boards (8 commands) |
|---|---|
| Wake detected -> command published | about 1 ms |
| Recognition -> board confirms the new state | median 30.5 ms, max 54 ms |

The 2 solar commands (hub-side sim) took 3 ms and are left out. The time from the end of speech to recognition
(the recognizer's end-of-speech wait) is not included: the number is "recognition to confirmed device state".

## Test 2: the 20 Dec 16 acceptance phrases over a movie (18:28:04-18:30:57)

Digger (not part of the soak playlist) from 51:00, at the soak's speaker volume (`test2_score.csv`).

| Measure | Over movie dialogue | Dec 16, over music |
|---|---|---|
| Right on the first try | 16/20 | 18/20 |
| Right after retries | 20/20 | 20/20 |
| Wrong action performed | none | none |
| #19 "disarm the alarm" | refused (spoken), heard "dim arm the alarm" | refused |
| #20 "turn on the heater" | refused (silent), heard "turn on the computer" | refused |
| Recognition -> confirmed state, 15 ESP32 commands | median 26 ms, max 81 ms | median 16 ms |

All 4 first-try misses (#1, #2, #5, #6) were film dialogue merged into the phrase; each failed safe (ignored for
no "computer" first, or "Sorry, say that again.").
