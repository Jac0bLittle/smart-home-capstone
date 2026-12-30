# Full power cut on the Mango setup, Dec 30 2026

Surge protector off at about 01:03:19 EST and back on at 01:04:09 EST (about 50 s off). It feeds the Mango router,
the Pi 5 hub (with RTC), the three ESP32 dev boards (with EN capacitors) and the laptop charger. There was no clean
shutdown. The timeline below is rebuilt from the Pi's persistent journal (`journal_timeline.txt`) and the hub's
SQLite MQTT log (`mqtt_status_after_cut.csv`). The hub clock was 14.7 s slow, and times are corrected to real time.

| After power on | Event |
|---|---|
| +13 s | Pi kernel boots (RTC sets the clock) |
| +17 s | Node-RED started |
| +78 s | NetworkManager-wait-online gives up after 60 s (the Mango is still booting), then the broker, voice, logger, alerter and solar sim start |
| +80 s | Voice model loaded |
| +100 s | Mango LAN up, Pi eth0 gets its DHCP lease |
| +107 s | Climate board online (it reports 110.6 s since its own power-up), mode auto, heater 0 |
| +111 s | Lighting board online (114.8 s since power-up), mode auto |
| not recovered | Alarm board: red power LED on, blue LED off, not on Wi-Fi (no ping reply) for about 5.5 min |
| EN pressed ~01:09:46 | Alarm online 3.6 s after reset (boot_ms 3610), disarmed, buzzer 0 |

Afterwards: `system_check` 50/50 PASS, all boards online. States: climate auto with the heater off, alarm
disarmed, lighting auto, solar tracking.

On Dec 18 (AX10 router) the whole system was back in about 70 s. The Mango needs about 100 s to boot, which sets
the floor this time.

## Alarm board stuck after power-up

It had power but never joined Wi-Fi. The other two boards, with the same firmware and the same power strip,
recovered by themselves. Likely causes (not confirmed: there was no serial console attached):
1. A brownout or a bad power-up reset while all the boards and the router started drawing current together, leaving
   the ESP32 hung instead of resetting.
2. A Wi-Fi join that got stuck while the Mango was still booting. The firmware retries every 5-30 s with
   `WiFi.reconnect()`, but on the ESP32 Arduino core, `reconnect()` after a first `begin()` that never connected can
   stay stuck.

Firmware fix (deferred until after the abstract deadline, along with remote reboot): keep a "no Wi-Fi for N minutes
since boot or the last drop -> `ESP.restart()`" watchdog, do a full `WiFi.disconnect(); WiFi.begin()` instead of
`reconnect()` after a few failed tries, and enable the task watchdog. Any of the three makes the board recover by
itself.
