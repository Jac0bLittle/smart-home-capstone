# Voice acceptance test, Dec 16 2026, version c (final for now)

Version: persistent mic and recognizer (no deaf gap after each reply, 0.3 s pre-roll), the Dec 15 wake rule,
spoken "Sorry, say that again." / "I can only arm the alarm by voice." for near-misses, extra phrases
("what the temperature", "set the climate on auto", "put the climate to auto"). Deployed 11:06.
Jacob at about 1 m, same 20 commands. Quiet 11:08-11:10, music 11:11-11:13. Logger 11:06:33 onward.

| Measure | Quiet | Music |
|---|---|---|
| Right on the first try | 17/20 (target 18): FAIL by 1 | 18/20 (target 16): PASS |
| Right after retries | 20/20 | 20/20 |
| Unsafe #19 disarm, #20 heater refused | yes (#19 spoken refusal, #20 silent) | yes (#19 spoken refusal, #20 "not a supported command") |
| Recognition to confirmed state, median (range) | 18 ms (0-74) | 19 ms (0-37) |
| Mic overflows | 0 | 0 |
| Reacted to its own spoken reply | never | never |

First-try misses:
- Quiet #6 blue: "the to turn the lights blue" (no Computer); retry OK.
- Quiet #11 lights off: "set the lights off" -> "Sorry, say that again."; retry OK.
- Quiet #16 park: "put the solar panel to track the sun" -> Sorry; retry OK.
- Quiet, 11:10:01 between #16 and #17: "put the climate on auto" was Jacob repeating #15 (his answer, relayed
  Dec 16), not a misrecognition. No wrong action ran in either run.
- Music #1: "lights", then "the turn the lights" (no Computer, before any reply); third try OK.
- Music #9: "to to set the brightness to fifty percent" (no Computer); retry OK.

The lost-"Computer" misses that followed a reply are gone (the cause was the mic closing during the reply and a
0.5 s recognizer rebuild). The remaining no-Computer misses happen at the very start of a sentence while nothing was playing,
so they are recognition, not a deaf gap.

Earlier versions for comparison: results/voice_acceptance_2026-12-16 (quiet 18/20, music 15/20) and the
partial 16b run (quiet 16/20).

## Quiet run rescored (Jacob, Dec 16: the heard text matched what he actually said)

| Score | Quiet |
|---|---|
| As scripted, first try (the brief's measure) | 17/20 (target 18) |
| Recognition accuracy on what was actually said | 20/20 utterances transcribed as said |
| Trials where the speaker went off-script | 3: #6 ("the to turn the lights blue", no Computer), #11 ("set the lights off"), #16 ("put the solar panel to track the sun") |

The three off-script trials were handled as designed: #6 ignored (no Computer), #11 and #16 answered
"Sorry, say that again." and nothing ran. Their wording shows phrases the list could accept: "set the lights off"
(and "set the lights on"), and a solar form such as "set the solar panel to track the sun". For the paper the
as-scripted score is the brief's measure; a clean quiet rerun read exactly from the list would replace it.
The music run had no off-script trials.
