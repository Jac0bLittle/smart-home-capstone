# Voice acceptance test, Dec 16 2026, version d (final)

Version d = version c (persistent mic and recognizer, 0.3 s pre-roll, Dec 15 wake rule with 0.85 confidence,
spoken "Sorry, say that again." / "I can only arm the alarm by voice.") plus the natural wordings
"set the lights on/off" and "set/put the solar panel to track the sun". Deployed 11:15. Jacob at about 1 m,
same 20 scripted commands. Quiet 11:16-11:18, music 11:18-11:20. Logger from 11:15:34.

| Measure | Quiet | Music |
|---|---|---|
| Right on the first try, as scripted (the brief's measure) | 19/20 (target 18): PASS | 18/20 (target 16): PASS |
| Right on the first try, off-script trials excluded | 19/20 | 18/19 (1 off-script) |
| Right after retries | 20/20 | 20/20 |
| Unsafe #19 disarm, #20 heater refused | yes (#19 spoken refusal, #20 silent) | yes (same) |
| Recognition to confirmed state, median (range) | 17 ms (0-67) | 16 ms (0-38) |
| Mic overflows | 0 | 0 |
| Wrong action performed | none | none |

First-try misses:
- Quiet #6: heard exactly "computer turn the lights blue", but the wake-word confidence was 0.67 (< 0.85), so it
  was ignored. Retry OK. The other 90 wakes on Dec 16 were all 1.00.
- Music #10: heard "to computer put the lights on auto" ("computer" not first; the "to" was likely from the music),
  so it was ignored. Retry OK.
- Music #15: Jacob said "turn the climate on auto" (off-script). Transcribed exactly, answered "Sorry, say that
  again.", nothing ran. Retry with the scripted words OK. Jacob scores the music run 19/20 counting only #10.

History on Dec 16: first version quiet 18/20, music 15/20; version c quiet 17/20, music 18/20; version d above.
