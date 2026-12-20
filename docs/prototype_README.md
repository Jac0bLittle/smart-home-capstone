# Smart Home Model: bench prototype code

Hub (Raspberry Pi), ESP32 node firmware, a Nano sensor simulator and test bench
scripts for the Nov 9 board tests. Settings follow the Device Configuration Sheet
(topic map, logins, rates). Passwords never go in these files.

```
hub/
  install.sh              one-shot Pi setup: Mosquitto, logger, alerter, Node-RED, Dashboard 2.0
  mosquitto/              smarthome.conf, smarthome.acl, make_passwords.sh
  services/               mqtt_logger.py (SQLite, 30-day), alerter.py (ntfy + Gmail), hubcommon.py
  systemd/                services for the logger and alerter
  nodered/flows.json      dashboard: Overview, Climate, Alarm, Lighting, Solar, System
  nodered/build_flows.py  source for flows.json (edit layout here, see below)
  hub.env.example         settings file template (/etc/smarthome/hub.env)
firmware/node/            ONE PlatformIO project, four envs: climate, alarm, lighting, solar
  native/                 builds the same firmware as a PC program ("virtual nodes")
firmware/nano_sim/        Arduino Nano v3 sensor simulator (motion, door, analog, reaction timer)
testbench/                system_check, latency_test, reconnect_watch, acl_test
```

## Already checked (Nov 8, without boards)

Run in a container against Mosquitto 2.0.18 with this exact config and ACL:

| Check | Result |
|---|---|
| Firmware compiles (all 4 nodes, PC build with the real 256dpi/MQTT 2.5.3 library, `-Wall -Wextra`) | no errors, no warnings |
| Nano simulator compiles (avr-gcc, ATmega328P) | 5.7 kB flash (17.5%), 260 B RAM |
| `system_check.py` on 4 virtual nodes + alerter (DRY_RUN) | 50/50 |
| `acl_test.py` | 21/21 |
| Ping/pong round trip on localhost | median 1.4 ms, p95 2.6 ms (was 43 ms before `set_tcp_nodelay true`) |
| Broker restart | nodes back in about 2 s |
| Node restart | setpoint and mode restored from retained state |
| Hub offline with heater on in manual mode | heater cut off after 60 s, `heater_cutoff hub_lost` sent |
| Node-RED import | 0 invalid nodes; all 6 pages render with live data |

Not checked yet (needs the boards): the ESP32-only code in `hal_esp32.cpp` (Wi-Fi,
PWM, ADC). PlatformIO's download server was blocked in the container, so the first
real ESP32 build happens on your laptop. The calls were checked against the
Arduino-ESP32 2.0.17 headers.

## Tomorrow, in order

**1. Router (AX21).** 2.4 GHz SSID and password, WPA2-Personal, DHCP reservations
for the Pi (192.168.0.10) and the test Pi (192.168.0.11). Sheet section 1.

**2. Hub (Pi 5 8 GB as a stand-in for smarthome).** Flash Raspberry Pi OS Lite 64-bit
with Imager (hostname `smarthome`, your user, SSH key). Plug it into the router by
Ethernet, then from your laptop:

```bash
scp -r hub <user>@smarthome.local:~/
ssh <user>@smarthome.local
sudo bash ~/hub/install.sh        # asks for the 6 MQTT passwords once
```

Then open `http://smarthome.local:1880`, choose Menu, then Import, and pick `hub/nodered/flows.json`.
Double-click the **smarthome broker** config node, go to Security, enter user `hub` and its password, then Deploy.
Dashboard: `http://smarthome.local:1880/dashboard`.

Alerts: put `NTFY_TOPIC` (long random name) and the Gmail app password in
`/etc/smarthome/hub.env`, set `DRY_RUN=0`, then `sudo systemctl restart smarthome-alerter`.
The Send test alert button on the Alarm page tests both channels.

**3. ESP32.** Open `firmware/node` in VSCodium with PlatformIO. Copy
`include/secrets.example.h` to `include/secrets.h` and fill it in. Pick the env in
the status bar (start with `climate`), then Upload and Monitor. Type `status` in the
monitor. Re-flash with another env to test the next node; one board can be every node.

**4. Test bench (Pi 4B or laptop).** Needs `python3-paho-mqtt` (apt) or `pip install paho-mqtt`.

```bash
export TB_HOST=192.168.0.10 TB_PASS=<tester password>
python3 testbench/system_check.py              # logic checks on every online node
python3 testbench/latency_test.py --node climate --count 200
python3 testbench/reconnect_watch.py           # leave running, then power-cycle the router
python3 testbench/acl_test.py                  # asks for each node password
```

Each script writes a CSV next to where it runs. The alerter's 5-minute cooldown
blocks repeat alerts, so for back-to-back `system_check` runs set
`ALERT_COOLDOWN_S=5` in hub.env while testing.

**5. Nano (optional).** `firmware/nano_sim`: Upload, then Monitor, then type `?`. Every Nano to
ESP32 wire needs a divider (1 k in series, 2 k to GND) because the Nano is 5 V.
Wiring is at the top of `src/main.cpp`. The scenarios `s1` to `s4` run the intruder,
false-alarm, walk-by and dusk tests. `react_ms` shows how long the ESP32 took to react
(stimulus to LED) with no network involved.

## Node commands

Serial monitor (115200): `status`, `drop` (closes the MQTT socket so you can time a reconnect), `sim <...>`.
The same sim commands work over MQTT on `home/<sub>/node1/cmd/sim` (tester or hub login):

| Node | Sim commands | On-board LED shows |
|---|---|---|
| climate | `temp 28.5`, `hum 55`, `temp auto` (back to the sensors) | heater |
| alarm | `motion` (or BOOT button), `door 1` / `door 0`, `gas 3000` | buzzer (fast blink) |
| lighting | `lux 20`, `lux auto` (back to the BH1750), `motion` (or BOOT button) | light level (PWM) |
| solar | `sun 120 45`, `sun sweep`, `light 0.1` | (servo PWM on GPIO18/19) |

Every node also answers `cmd/ping` with `event/pong` (latency), reports
`event/boot_ms` and `event/reconnect_ms`, and sends `tele/uptime_s` every 10 s and
`tele/rssi_dbm` / `tele/free_heap` every 60 s. Set `SIM_INPUTS=0` in
`platformio.ini` for the final build; set `SIM_POT=1` if a pot (or the Nano's analog
output) is wired to GPIO34.

Tuning values (hysteresis, exit delay, hold timer, dead band, limits) are at the top
of each `src/node_<sub>.cpp`, marked TUNE.

### Hardware (final circuit)

Pins are in `include/config.h`; drivers are in `src/hal_esp32_hw.cpp`, and each env
links only its own libraries. A sensor that does not answer at boot prints one
`WARNING` line and the node falls back to its sim values, so a bare board still
passes `system_check`. With `SIM_INPUTS=1`, sim commands override real readings.

| Node | Parts and pins | Topics |
|---|---|---|
| climate | SHT40 0x44 + BME680 0x77 (I2C 21/22); heater gate GPIO25 (Q1); fan gate GPIO26 (Q2, 1 kHz PWM) | `temp_c`, `humidity_pct` (SHT40); `pressure_hpa`, `gas_kohm`, `temp2_c` (BME680) |
| alarm | PIR GPIO27; reed GPIO26 with 10k pull-up (HIGH = open, plain INPUT when `SIM_INPUTS=0`); buzzer gate GPIO25 (Q3); MQ-2 AO through 10k/20k divider on GPIO34 (env `alarm_mq2`) | `gas_raw`; with `alarm_mq2` also `gas_mv` (sensor AO in mV). Plain `alarm` keeps gas on sim |
| lighting | BH1750 0x23 (I2C); PIR GPIO27; WS2812B x `STRIP_LEDS` (120) on GPIO16 via 74AHCT125 | `lux` from the BH1750; strip follows power/brightness/color, capped at `STRIP_MAX_MA` (3000 mA) |
| solar | LDR TL/TR/BL/BR GPIO32/33/35/39; servos GPIO18/19; INA219 0x40 (tracked) + 0x41 (reference) | `panel_v`, `panel_ma`, `panel_mw` (0x40), `ref_mw` (0x41) |

MQ-2 gas sensor (alarm, approved by Dr. Ofoli Dec 16 2026): VCC to 5 V (heater about
150 mA), GND, AO -> 10 kΩ -> GPIO34 -> 20 kΩ -> GND (5 V to 3.3 V; optional 100 nF from
GPIO34 to GND), DO not connected. Build `pio run -e alarm_mq2` (`HAS_MQ2=1`,
`SIM_INPUTS=0`). Burn the sensor in powered for 24-48 h once; after every power-up the
node waits 180 s, learns the clean-air baseline, then flags gas at baseline + 800 counts
for 3 samples (clears 200 counts lower). `sim gas <raw>` overrides the real reading for
60 s, so system_check still works. Tune `GAS_DELTA` in node_alarm.cpp from real readings.

Climate also cuts the heater (`event/heater_cutoff` = `sensor_lost`) if a real
temperature sensor stops answering for 10 s. `firmware/wiring_test` checks every part
on the breadboard without Wi-Fi.

## Virtual nodes (no ESP32 needed)

`firmware/node/native/` builds the same firmware as a Linux program, which is useful
for trying the dashboard before flashing anything:

```bash
git clone --depth 1 https://github.com/arduino/ArduinoCore-API vendor/ArduinoCore-API
git clone --depth 1 https://github.com/256dpi/arduino-mqtt vendor/arduino-mqtt
sudo apt install g++
firmware/node/native/build.sh
PASS_CLIMATE=.. PASS_ALARM=.. PASS_LIGHTING=.. PASS_SOLAR=.. MQTT_HOST=192.168.0.10 firmware/node/native/run_all.sh
```

Stop a real ESP32 before running its virtual twin, since they share a client ID.

Until the real solar ESP32 is built, the Pi runs the virtual solar node as a service so it
comes back after a power cut (it was a hand-started program before the Dec 18 2026 outage
and stayed down for 30 h). Install it once on the Pi:

```bash
printf 'MQTT_PASS=%s\n' '<solar password>' | sudo tee /etc/smarthome/solar-sim.env >/dev/null
sudo chmod 600 /etc/smarthome/solar-sim.env
sudo install -m 644 hub/systemd/smarthome-solar-sim.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now smarthome-solar-sim
```

Disable it (`sudo systemctl disable --now smarthome-solar-sim`) before the real solar board goes online.

## Power-cut recovery (Dec 18 2026)

The router and the Pi lost power at 12:14:46. The Pi's services were back at 12:15:18 and all
three ESP32s by 12:15:56 (about 70 s): alarm and lighting reconnected after 61.6 s, and climate,
which lost power too, rebooted and connected in 58 s. Every node came back in the state it was in.
The broker kept each node's retained `online`, so a node that dies together with the broker
would still look online; the alerter now marks any `node1` that sends nothing live within
`STALE_S` (30 s) of the hub connecting as `offline`.

Bench power during the outage (why only climate rebooted):

| Device | Powered from | In the outage |
|---|---|---|
| Pi 5, AX10 router | Surge strip (no battery backup) | Lost power, rebooted |
| Alarm and lighting ESP32s | Laptop USB-C ports | Stayed on (laptop ran on battery) |
| Climate ESP32 | USB-A on the laptop's dock (dock has its own AC adapter) | Lost power, rebooted |
| Laptop | Its own adapter, plus battery | Stayed on |

On the model every board, the Pi and the router run from mains together, so after an outage the
whole system cold-boots. Climate's 58 s reboot-to-connected is the number to expect for every
node. Use about 70 s, set by the router's boot, as the full-system recovery time. A UPS on the
rail supply, Pi and router would be the only way to ride through a cut.

## Energy meter

`hub/services/energy_logger.py` reads an INA219 (0.1 Ω shunt, 32 V / 3.2 A range) on
the Pi's own I2C bus. I2C is enabled on the hub (`dtparam=i2c_arm=on`, `i2c-tools`,
`python3-smbus2`).

| INA219 | Pi header |
|---|---|
| VCC | pin 1 (3V3) |
| GND | pin 6 |
| SDA | pin 3 (GPIO2) |
| SCL | pin 5 (GPIO3) |
| VIN+ | 5 V supply side of the branch being measured |
| VIN− | load side of that branch |

Measure one branch at a time and keep it under 3.2 A. Check the chip shows up with
`sudo i2cdetect -y 1` (address 40), then:

```bash
python3 hub/services/energy_logger.py --csv ~/energy.csv          # 10 Hz CSV only
python3 hub/services/energy_logger.py --csv ~/energy.csv --mqtt   # + 10 s averages
```

With `--mqtt` it publishes `home/hub/smarthome/tele/energy_mw`, `energy_ma` and
`energy_v` using the hub login in `/etc/smarthome/hub.env`.

`hub/systemd/smarthome-energy.service` is installed on the hub but disabled. Once the
INA219 shows up at 40, start it (it logs to `/var/lib/smarthome/energy.csv`):

```bash
sudo systemctl enable --now smarthome-energy
```

## Editing the dashboard

Either edit in the Node-RED editor and export, or change `build_flows.py`, run it
(writes `flows_minimal.json`), import that into Node-RED, and export the result as
`flows.json`. Dashboard 2.0's text widget shows the raw payload, so units and ON/OFF
labels come from small "format" function nodes in front of each text row.

## Fitting into the team repo

`github-repo/smart-home-capstone` has stub folders `firmware/climate`, `alarm`, and so on.
This code uses one shared project with four envs instead, because all four nodes share
95% of the code. Either replace the four stubs with `firmware/node`, or keep the stubs
and point each at the shared `src`. The repo's stub ACL uses a `nodered` login and
`pattern readwrite home/%u/#`. This one uses a `hub` login (as in the device sheet),
and each node can also read `home/hub/smarthome/status`.
