"""Summarise B4 reconnect tests from reconnect_b4.csv + b4_actions.csv.
usage: python b4_analyze.py <dir>"""
import csv, sys, statistics as st, datetime as dt, os

d = sys.argv[1]
def t(s):
    return dt.datetime.strptime(s, "%H:%M:%S.%f")

ev = [r for r in csv.DictReader(open(os.path.join(d, "reconnect_b4.csv")))]
for r in ev: r["t"] = t(r["time"])
acts = [r for r in csv.DictReader(open(os.path.join(d, "b4_actions.csv")))]
for a in acts: a["t"] = t(a["time"])
acts.sort(key=lambda a: a["t"])
REAL = ["climate", "alarm", "lighting"]

res = {}   # type -> list of (node, recovery_s, reconnect_ms)
fails = []
for i, a in enumerate(acts):
    end = acts[i + 1]["t"] if i + 1 < len(acts) else a["t"] + dt.timedelta(seconds=300)
    nodes = [a["target"].split()[0]] if a["type"] == "node_drop" else REAL
    for n in nodes:
        key = f"{n}/node1"
        win = [r for r in ev if r["node"] == key and a["t"] <= r["t"] < end]
        on = next((r for r in win if r["what"] == "ONLINE" or (r["what"] == "status(ret)" and r["value"] == "online")), None)
        off = next((r for r in win if r["what"] == "OFFLINE"), None)
        rc = next((r for r in win if r["what"] == "reconnect_ms"), None)
        if not on and not rc:
            fails.append((a["type"], a["target"], n)); continue
        rec = (on["t"] - a["t"]).total_seconds() if on else None
        offlen = (on["t"] - off["t"]).total_seconds() if on and off else None
        res.setdefault(a["type"], []).append((n, rec, offlen, int(rc["value"]) if rc else None))

def s3(v):
    v = [x for x in v if x is not None]
    if not v: return "n/a"
    return f"min {min(v):.2f} / median {st.median(v):.2f} / max {max(v):.2f} (n={len(v)})"

for typ, rows in res.items():
    print(f"== {typ}: {sum(1 for a in acts if a['type']==typ)} events, {len(rows)} node recoveries")
    print("   action -> back ONLINE (s):", s3([r[1] for r in rows]))
    print("   broker-seen offline time (s):", s3([r[2] for r in rows]))
    print("   node reconnect_ms:", s3([r[3] for r in rows]))
    for n in REAL:
        print(f"     {n:9s} reconnect_ms:", s3([r[3] for r in rows if r[0] == n]))
print("did not come back by itself:", fails or "none")
