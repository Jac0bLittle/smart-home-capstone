#!/usr/bin/env python3
"""Energy meter: INA219 on the Pi's I2C bus -> CSV (10 Hz) and MQTT averages (every 10 s).

Wiring (Pi 40-pin header): VCC -> pin 1 (3V3), GND -> pin 6, SDA -> pin 3, SCL -> pin 5.
VIN+ goes to the 5 V supply side and VIN- to the load side of ONE branch. Keep it under 3.2 A.

Usage:
    python3 energy_logger.py --csv ~/energy.csv            # log only
    python3 energy_logger.py --csv ~/energy.csv --mqtt     # also publish to the broker
MQTT uses the hub login from /etc/smarthome/hub.env and publishes
home/hub/smarthome/tele/energy_mw, energy_ma, energy_v.
"""
import argparse
import csv
import os
import sys
import time
from datetime import datetime, timezone

try:
    from smbus2 import SMBus
except ImportError:
    sys.exit("smbus2 is missing: sudo apt install python3-smbus2")

REG_CONFIG, REG_SHUNT, REG_BUS, REG_POWER, REG_CURRENT, REG_CAL = 0, 1, 2, 3, 4, 5
# 32 V bus range, PGA /8 (+-320 mV), 12-bit bus and shunt ADC, continuous shunt + bus.
CONFIG_32V_3A2 = 0x399F
# 0.1 ohm shunt, 3.2 A max: current LSB = 100 uA -> cal = 0.04096 / (100e-6 * 0.1) = 4096.
CURRENT_LSB_MA = 0.1
CALIBRATION = 4096
POWER_LSB_MW = 20 * CURRENT_LSB_MA

TOPIC = "home/hub/smarthome/tele/"


def _swap(word):
    return ((word & 0xFF) << 8) | (word >> 8)


class INA219:
    def __init__(self, bus_no=1, addr=0x40):
        self.addr = addr
        self.bus = SMBus(bus_no)
        try:
            self.bus.read_byte(addr)
        except OSError:
            self.bus.close()
            raise RuntimeError(f"no INA219 at 0x{addr:02x} on /dev/i2c-{bus_no} "
                               "(check wiring: SDA pin 3, SCL pin 5, VCC pin 1, GND pin 6)")
        self._write(REG_CONFIG, 0x8000)  # reset
        time.sleep(0.01)
        self._write(REG_CAL, CALIBRATION)
        self._write(REG_CONFIG, CONFIG_32V_3A2)

    def _write(self, reg, value):
        self.bus.write_word_data(self.addr, reg, _swap(value))

    def _read(self, reg, signed=False):
        v = _swap(self.bus.read_word_data(self.addr, reg))
        if signed and v & 0x8000:
            v -= 0x10000
        return v

    def read(self):
        """Return (bus_v, shunt_mv, current_ma, power_mw)."""
        self._write(REG_CAL, CALIBRATION)  # survives a brown-out reset of the chip
        shunt_mv = self._read(REG_SHUNT, signed=True) * 0.01
        bus_v = (self._read(REG_BUS) >> 3) * 0.004
        current_ma = self._read(REG_CURRENT, signed=True) * CURRENT_LSB_MA
        power_mw = self._read(REG_POWER) * POWER_LSB_MW
        return bus_v, shunt_mv, current_ma, power_mw

    def close(self):
        self.bus.close()


def make_mqtt():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from hubcommon import load_env, make_client, connect
    load_env()
    client = make_client("energy-logger")
    connect(client)
    client.loop_start()
    return client


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", required=True, help="CSV file to append to")
    ap.add_argument("--mqtt", action="store_true", help="publish 10 s averages to the broker")
    ap.add_argument("--addr", type=lambda s: int(s, 0), default=0x40)
    ap.add_argument("--bus", type=int, default=1)
    ap.add_argument("--rate", type=float, default=10.0, help="samples per second")
    ap.add_argument("--period", type=float, default=10.0, help="seconds per MQTT average")
    a = ap.parse_args()

    try:
        meter = INA219(a.bus, a.addr)
    except (RuntimeError, FileNotFoundError, PermissionError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    client = make_mqtt() if a.mqtt else None
    path = os.path.expanduser(a.csv)
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    f = open(path, "a", newline="")
    w = csv.writer(f)
    if new:
        w.writerow(["time", "bus_v", "shunt_mv", "current_ma", "power_mw"])
    print(f"Logging INA219 0x{a.addr:02x} at {a.rate:g} Hz to {path}"
          + (" and MQTT" if client else "") + ". Ctrl+C to stop.")

    dt = 1.0 / a.rate
    acc = []
    t_pub = time.monotonic() + a.period
    t_next = time.monotonic()
    try:
        while True:
            v, smv, ma, mw = meter.read()
            w.writerow([datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                        f"{v:.3f}", f"{smv:.2f}", f"{ma:.1f}", f"{mw:.0f}"])
            acc.append((v, ma, mw))
            now = time.monotonic()
            if now >= t_pub and acc:
                n = len(acc)
                av, ama, amw = (sum(x[i] for x in acc) / n for i in range(3))
                f.flush()
                if client:
                    client.publish(TOPIC + "energy_v", f"{av:.3f}")
                    client.publish(TOPIC + "energy_ma", f"{ama:.1f}")
                    client.publish(TOPIC + "energy_mw", f"{amw:.0f}")
                print(f"{n} samples: {av:.3f} V  {ama:.1f} mA  {amw:.0f} mW", flush=True)
                acc.clear()
                t_pub += a.period
            t_next += dt
            time.sleep(max(0.0, t_next - time.monotonic()))
    except KeyboardInterrupt:
        pass
    finally:
        f.close()
        meter.close()
        if client:
            client.loop_stop()
            client.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())
