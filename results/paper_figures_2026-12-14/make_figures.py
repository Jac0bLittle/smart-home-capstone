"""Paper figures and results table from the Dec 13-14 2026 test data.

usage: python make_figures.py        (run from this folder; needs matplotlib + numpy)
Reads ../phase1_2026-12-13 and ../phase_b_2026-12-14, writes figures, table_results.*
"""
import csv
import datetime as dt
from decimal import Decimal, ROUND_HALF_UP
import os
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = os.path.join(HERE, "..", "phase1_2026-12-13")
PB = os.path.join(HERE, "..", "phase_b_2026-12-14")
REAL = ["climate", "alarm", "lighting"]

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.linewidth": 0.6,
    "lines.linewidth": 1.0, "pdf.fonttype": 42, "ps.fonttype": 42,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})
W = 3.5  # IEEE single column, inches


def save(fig, name):
    fig.savefig(os.path.join(HERE, name + ".pdf"))
    fig.savefig(os.path.join(HERE, name + ".png"), dpi=300)
    plt.close(fig)


def p95(v):
    """Nearest-rank 95th percentile, as testbench/latency_test.py reports it."""
    v = sorted(v)
    return v[min(len(v) - 1, int(round(0.95 * len(v))) - 1)]


def stats(v):
    v = [x for x in v if x is not None]
    return dict(min=min(v), median=st.median(v), p95=p95(v), max=max(v), n=len(v))


# ---------------- a. latency CDF ----------------
def rtt(name):
    with open(os.path.join(PB, f"b3_{name}.csv")) as f:
        return [float(r["rtt_ms"]) for r in csv.DictReader(f) if r["rtt_ms"] not in ("", "lost")]


lat = {f"{n} alone": rtt(f"single_{n}") for n in REAL}
lat.update({f"{n}, all 3 at once": rtt(f"concurrent_{n}") for n in REAL})
lat["virtual node (no Wi-Fi)"] = rtt("virtual_solar")

fig, ax = plt.subplots(figsize=(W, 2.3))
styles = {"climate": ("-", "o"), "alarm": ("--", "s"), "lighting": (":", "^")}
for label, v in lat.items():
    x = np.sort(v)
    y = np.arange(1, len(x) + 1) / len(x)
    if label.startswith("virtual"):
        ax.plot(x, y, color="0.0", ls="-.", lw=1.0, label=label)
        continue
    node = label.split()[0].rstrip(",")
    ls, mk = styles[node]
    conc = "all 3" in label
    ax.plot(x, y, color="0.55" if conc else "0.0", ls=ls, marker=mk, markevery=40,
            ms=3, mfc="white" if conc else "0.0", label=label)
ax.set_xscale("log")
ax.set_xlabel("MQTT round-trip time (ms)")
ax.set_ylabel("Cumulative fraction")
ax.set_ylim(0, 1.01)
ax.grid(True, which="both", lw=0.3, color="0.85")
ax.legend(loc="lower right", frameon=False, ncol=1, handlelength=2.6)
save(fig, "fig_latency_cdf")

# ---------------- b. reconnect by outage type ----------------
def t(s):
    return dt.datetime.strptime(s, "%H:%M:%S.%f")


with open(os.path.join(PB, "reconnect_b4.csv")) as f:
    ev = list(csv.DictReader(f))
for r in ev:
    r["t"] = t(r["time"])
with open(os.path.join(PB, "b4_actions.csv")) as f:
    acts = sorted(csv.DictReader(f), key=lambda a: a["time"])
for a in acts:
    a["t"] = t(a["time"])

reconn = {}   # type -> list of node-measured reconnect seconds
offline = {}  # type -> broker-seen offline seconds
for i, a in enumerate(acts):
    end = acts[i + 1]["t"] if i + 1 < len(acts) else a["t"] + dt.timedelta(seconds=300)
    nodes = [a["target"].split()[0]] if a["type"] == "node_drop" else REAL
    for n in nodes:
        win = [r for r in ev if r["node"] == f"{n}/node1" and a["t"] <= r["t"] < end]
        # Same rule as b4_analyze.py: a retained "online" also counts as back.
        on = next((r for r in win if r["what"] == "ONLINE"
                   or (r["what"] == "status(ret)" and r["value"] == "online")), None)
        off = next((r for r in win if r["what"] == "OFFLINE"), None)
        rc = next((r for r in win if r["what"] == "reconnect_ms"), None)
        if rc:
            reconn.setdefault(a["type"], []).append(int(rc["value"]) / 1000)
        if on and off:
            offline.setdefault(a["type"], []).append((on["t"] - off["t"]).total_seconds())

order = [("node_drop", "Node socket\ndrop"), ("mosquitto_restart", "Broker\nrestart"),
         ("router_cycle", "Router power\ncycle")]
fig, ax = plt.subplots(figsize=(W, 2.3))
data = [reconn[k] for k, _ in order]
ax.boxplot(data, widths=0.5, showfliers=False, medianprops=dict(color="0.0", lw=1.2),
           boxprops=dict(lw=0.7), whiskerprops=dict(lw=0.7), capprops=dict(lw=0.7))
rng = np.random.default_rng(1)
for i, v in enumerate(data, start=1):
    ax.scatter(i + rng.uniform(-0.15, 0.15, len(v)), v, s=7, facecolors="white",
               edgecolors="0.25", linewidths=0.6, zorder=3)
    ax.annotate(f"median {st.median(v):.3g} s\nn = {len(v)}", (i + 0.3, st.median(v)),
                fontsize=6.5, va="center")
ax.set_yscale("log")
ax.set_xticks(range(1, len(order) + 1), [l for _, l in order])
ax.set_ylabel("Node reconnect time (s)")
ax.set_xlim(0.5, len(order) + 1.15)
ax.grid(True, axis="y", which="both", lw=0.3, color="0.85")
save(fig, "fig_reconnect")

# ---------------- c. hub soak ----------------
times, temps, mems = [], [], []
with open(os.path.join(P1, "hub_overnight.csv")) as f:
    for row in csv.reader(f):
        times.append(dt.datetime.fromisoformat(row[0]).replace(tzinfo=None))
        temps.append(float(row[1].replace("'C", "")))
        mems.append(int(row[3]))
hours = [(x - times[0]).total_seconds() / 3600 for x in times]
soak_h = hours[-1]
throttled = sum(1 for row in csv.reader(open(os.path.join(P1, "hub_overnight.csv"))) if row[2] != "0x0")

fig, (a1, a2) = plt.subplots(2, 1, figsize=(W, 2.7), sharex=True)
a1.plot(hours, temps, color="0.0", lw=0.6)
a1.set_ylabel("SoC temp. (\u00b0C)")
a1.grid(True, lw=0.3, color="0.85")
a2.plot(hours, mems, color="0.0", lw=0.6)
slope, icpt = np.polyfit(hours, mems, 1)
a2.plot([0, soak_h], [icpt, icpt + slope * soak_h], color="0.4", ls="--", lw=0.8,
        label=f"trend {slope:+.1f} MB/h")
a2.set_ylabel("Memory used (MB)")
a2.set_xlabel("Elapsed time (h)")
a2.set_xlim(0, soak_h)
a2.legend(loc="lower right", frameon=False)
a2.grid(True, lw=0.3, color="0.85")
fig.align_ylabels((a1, a2))
save(fig, "fig_hub_soak")

# ---------------- d. table ----------------
boards = list(csv.DictReader(open(os.path.join(PB, "boards.csv"))))
rows = []


def add(metric, unit, s, note=""):
    rows.append(dict(metric=metric, unit=unit, min=s.get("min"), median=s.get("median"),
                     p95=s.get("p95"), max=s.get("max"), n=s.get("n"), note=note))


add("Boot to MQTT connected", "ms", stats([float(b["boot_to_mqtt_ms"]) for b in boards if b["node"] in REAL]),
    "3 ESP32 boards, one boot each")
for n in REAL:
    add(f"RTT {n}, alone", "ms", stats(lat[f"{n} alone"]), "0 % loss")
for n in REAL:
    add(f"RTT {n}, all 3 at once", "ms", stats(lat[f"{n}, all 3 at once"]), "0 % loss")
add("RTT virtual node (no Wi-Fi)", "ms", stats(lat["virtual node (no Wi-Fi)"]), "Pi-local reference")
add("Broker restart: node reconnect", "s", stats(reconn["mosquitto_restart"]), "10 restarts x 3 boards")
add("Broker restart: offline seen by broker", "s", stats(offline["mosquitto_restart"]), "")
add("Node socket drop: reconnect", "s", stats(reconn["node_drop"]), "10 per board")
add("Router power cycle: node reconnect", "s", stats(reconn["router_cycle"]),
    "10 valid cycles x 3 boards")
add("Router power cycle: offline seen by broker", "s", stats(offline["router_cycle"]), "")
add("Hub SoC temperature (soak)", "deg C", stats(temps), f"throttled samples: {throttled}")
add("Hub memory used (soak)", "MB", stats(mems), f"trend {slope:+.1f} MB/h")
rows.append(dict(metric="Soak duration", unit="h", min=None, median=round(soak_h, 1), p95=None,
                 max=None, n=len(times), note="1 sample/min, 0 gaps, 0 service restarts"))
rows.append(dict(metric="system_check (3 real + 1 virtual node)", unit="checks", min=None,
                 median="50/50", p95=None, max=None, n=None, note="Dec 13 and Dec 14"))
rows.append(dict(metric="acl_test (node logins)", unit="checks", min=None, median="21/21",
                 p95=None, max=None, n=None, note="27/27 with the voice login, Dec 14"))


def fmt(x, unit):
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if unit == "s":
        return f"{x:.3g}" if x < 10 else f"{x:.1f}"
    if unit == "MB" or unit == "checks":
        return f"{x:.0f}"
    # Half up, so a median of 13.95 ms prints 14.0 as in SUMMARY.md.
    return str(Decimal(str(round(x, 6))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


cols = ["metric", "unit", "min", "median", "p95", "max", "n", "note"]
with open(os.path.join(HERE, "table_results.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    for r in rows:
        w.writerow([r["metric"], r["unit"]] + [fmt(r[c], r["unit"]) for c in ("min", "median", "p95", "max")]
                   + [r["n"] if r["n"] is not None else "", r["note"]])


def tex(s):
    return str(s).replace("%", r"\%").replace("_", r"\_").replace("deg C", r"$^\circ$C").replace("#", r"\#")


with open(os.path.join(HERE, "table_results.tex"), "w", newline="\n") as f:
    f.write("% Generated by make_figures.py. Needs no extra packages.\n")
    f.write("\\begin{table}[t]\n\\centering\n\\caption{Measured performance of the prototype}\n"
            "\\label{tab:results}\n\\footnotesize\n\\setlength{\\tabcolsep}{3pt}\n"
            "\\begin{tabular}{|l|c|r|r|r|r|r|}\n\\hline\n"
            "Metric & Unit & Min & Median & P95 & Max & $n$ \\\\\n\\hline\n")
    for r in rows:
        vals = [fmt(r[c], r["unit"]) for c in ("min", "median", "p95", "max")]
        f.write(" & ".join([tex(r["metric"]), tex(r["unit"])] + [tex(v) for v in vals]
                           + [str(r["n"] or "")]) + " \\\\\n")
    f.write("\\hline\n\\end{tabular}\n\\end{table}\n")

# numbers the captions and the summary check use
summary = {
    "lat": {k: stats(v) for k, v in lat.items()},
    "reconn": {k: stats(v) for k, v in reconn.items()},
    "offline": {k: stats(v) for k, v in offline.items()},
    "soak_h": soak_h, "temp": stats(temps), "mem": stats(mems), "slope": slope,
    "samples": len(times), "throttled": throttled,
}
if __name__ == "__main__":
    import json
    print(json.dumps(summary, indent=1, default=float))
