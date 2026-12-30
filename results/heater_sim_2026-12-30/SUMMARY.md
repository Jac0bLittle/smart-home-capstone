# Heater safety cut-offs, Dec 30 2026 (climate node, sim inputs, nothing wired)

Run from the hub with `testbench/heater_sim_test.py` (tester login over MQTT). The climate node is a bare ESP32 dev
board; `sim temp <C>` overrides the temperature, and the on-board LED mirrors the heater output.

| Test | How | Expected | Result |
|---|---|---|---|
| over_temp | manual, heater on, `sim temp 41` | cut-off at >= 40 C | PASS: `heater_cutoff over_temp`, heater off 197 ms after the hot reading |
| over_temp lockout | heater on again while still 41 C | refused until < 35 C | PASS: stayed off |
| hub_lost | manual, heater on, hub status faked "offline" (not retained) | cut-off after 60 s | PASS: `hub_lost` at 60.2 s, heater off |
| max_on_time | manual, heater on at 22 C | cut-off after 15 min | PASS: `max_on_time` at 15.00 min, heater off |

Heater on command -> confirmed on: 171-191 ms. Restored after: mode auto, heater 0, setpoint 22.0, sim temp 22,
hub status "online" re-sent. The `sensor_lost` cut-off needs a real sensor that stops answering, so it was not run.
