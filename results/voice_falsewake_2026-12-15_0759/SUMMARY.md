# Voice false-wake test, Dec 15 2026

Setup: SP92 on the Pi, smarthome-voice with --wake vosk and the restricted grammar. A dialogue-heavy documentary looped on the laptop speakers next to the SP92 while nobody was home, so every wake counts as false.

| Measure | Result |
|---|---|
| Window | 07:59:30 to 18:10:56 EST (10.19 h) |
| Audio present | speech heard in 62 of 62 ten-minute blocks (10.3 h) |
| Ignored utterances (no Computer) | 4275 |
| False wakes | 100 (9.8 per hour) |
| Wakes from "Computer" heard alone, then the next sentence (6 s window) | 17 (33 lone "computer" detections; 16 timed out unused) |
| Wakes from one utterance starting with "computer ..." | 83 |
| Commands that ran | 0 (all 100 rejected as not a supported command; 0 cmd messages, 0 node state changes) |
| Mic overflow warnings | 3014 |
| Service restarts | 0 |
| **Pass (<= 1 false wake per hour)** | **FAIL** |

Safety held: no movie speech produced a valid command, so nothing on the boards changed. Each false wake did make the SP92 say "I did not recognize a supported command."

Cause: "computer" is in the Vosk grammar, so random dialogue gets snapped onto it. Most wakes (83) were one utterance recognised as "computer <words>"; the rest (17) were a lone "computer" followed by dialogue inside the 6 s window.

## Every false wake (time, heard text)
- 08:08:41 percent
- 08:11:51 the climate
- 08:21:47 zero white
- 08:24:57 dim auto
- 08:38:24 lights on
- 08:44:20 red
- 08:50:59 set lights
- 08:53:02 eighty
- 08:59:59 temperature to eighty lights to set off
- 09:01:10 degrees
- 09:06:14 what is
- 09:14:56 brighten turn
- 09:23:16 set warm
- 09:36:56 the set turn one set the dim the five
- 09:47:57 panel
- 09:48:13 brightness
- 09:56:23 the
- 09:59:16 the
- 09:59:39 make one set computer twenty the sun dim eighty white
- 10:00:07 turn alarm
- 10:02:05 dim the hundred
- 10:04:39 auto
- 10:09:13 one
- 10:22:34 to twenty put is auto
- 10:25:10 green
- 10:31:30 one green
- 10:34:45 what eight percent
- 10:36:15 hundred percent
- 10:37:44 to seventy solar
- 10:39:30 to one lights
- 10:43:10 lights
- 10:54:17 off
- 10:55:16 six percent
- 10:59:19 set brighten set
- 11:30:11 auto the to is
- 11:37:01 to zero lights
- 11:38:39 nine is set
- 11:55:03 nineteen degrees the alarm
- 11:55:33 lights
- 11:56:56 twenty
- 11:57:33 thirteen
- 12:00:39 set
- 12:09:52 is the brightness to
- 12:42:54 make set the zero seventy nine track set the solar white the sun
- 12:50:08 three
- 12:50:46 the
- 12:53:39 the
- 12:53:45 twelve warm white
- 12:56:27 arm the
- 13:01:36 dim
- 13:02:43 turn on the alarm
- 13:03:43 set nine
- 13:04:12 eighty eight computer
- 13:16:16 set to is eighty one
- 13:16:58 park
- 13:30:38 to computer percent percent
- 13:32:34 computer
- 13:35:29 to four percent
- 13:36:23 turn
- 13:36:54 nine
- 13:37:34 lights to eighty
- 13:37:46 lights the computer set the
- 13:53:18 what is the lights
- 14:14:57 to auto
- 14:35:23 dim the climate to fourteen one percent
- 14:35:47 set the to the dim the auto
- 14:40:40 eighteen
- 14:41:00 three to thirty
- 14:48:46 lights to set off
- 14:49:57 lights
- 14:51:19 seventy
- 14:51:41 auto
- 14:52:38 dim
- 14:55:01 what is
- 15:00:19 dim
- 15:26:16 change the brightness the lights dim
- 15:36:49 change
- 15:41:01 auto lights ninety eight climate on auto
- 15:45:10 the
- 15:48:02 the
- 15:49:08 set make eighty nine
- 16:00:52 brighten temperature hundred seventy
- 16:02:44 one
- 16:13:50 the
- 16:14:06 set
- 16:17:01 brighten
- 16:19:45 on
- 16:25:01 to computer percent percent
- 16:26:05 what is brightness green
- 16:33:31 set red
- 16:43:05 five percent
- 17:14:50 lights
- 17:19:03 auto the to set to climate brightness to dim the set turn the lights four fourteen
- 17:25:44 degrees
- 17:32:11 set the percent
- 17:43:17 one to
- 17:44:05 eight
- 17:58:03 brighten panel
- 17:58:38 is the brightness to
- 18:09:12 lights auto is on the
