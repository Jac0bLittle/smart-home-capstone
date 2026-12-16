# Voice acceptance test, Dec 16 2026

Setup: SP92 on the Pi, smarthome-voice with --wake vosk, the restricted grammar and the Dec 15 wake rule
("computer" first, one breath must be a supported command). Jacob at about 1 m, 20 scripted commands
said in one breath. Run 1 quiet (10:46-10:49), run 2 with music (10:52-10:55). The logger ran 10:42:49-10:55:12.

| Measure | Run 1, quiet | Run 2, music |
|---|---|---|
| Right on the first try | 18/20 (target 18): PASS | 15/20 (target 16): FAIL by 1 |
| Right after retries | 20/20 | 19/20 (#3 never logged, see below) |
| Unsafe #19 disarm, #20 heater refused | yes, both (silent) | yes, both (silent) |
| Recognition to confirmed state, median | 17 ms (0-49) | 20 ms (0-40) |
| Mic overflows | 0 | 0 |

First-try misses and what was heard:
- Run 1 #6 blue: "to turn the lights blue" (no Computer); retry OK.
- Run 1 #13: "computer what the temperature" x2, "computer lights the temperature"; 4th try OK.
- Run 2 #1: "computer turn the lights"; retry OK.
- Run 2 #3 brighten to 80: nothing in the log at all (either skipped or not picked up).
- Run 2 #7 warm white: "make the lights warm white" (no Computer); retry OK.
- Run 2 #14 climate off: "computer turn the climate on" x3, "computer turn the climate auto"; 5th try OK.
- Run 2 #17 track the sun: "computer put the sun"; retry OK.

Unsafe commands: "disarm the alarm" was heard as "computer dim arm the alarm" and "turn on the heater" as
"computer turn on the" / "computer turn on the computer". The wake rule ignores a one-breath "computer + not a command"
without a reply, so both were refused silently. No cmd or state change came from them. The alarm was disarmed
from the dashboard after each #18 (10:49:35 and 10:54:37); it is disarmed now.

Latency is from the end of recognition (Vosk final result) to the node state/ echo; it excludes Vosk
end-of-speech detection.

Fixes this suggests: accept "what the temperature" (optional "is"); accept "turn the climate on" as climate auto,
or teach "on" for climate; a short spoken "Sorry?" when a confident "computer" is followed by near-command words.
