#!/usr/bin/env python3
"""Per-movie false-wake analysis for a voice_logger.py folder.
Usage: python3 analyze_falsewake.py <folder> [dec15_folder]
Writes <folder>/PER_MOVIE.md and prints it."""
import csv, datetime as dt, json, os, sys

PLAYLIST = [('You Can See Everything', '2:54:22'), ('Brokeback Mountain', '2:14:16'), ('Primetime', '1:49:49'),
            ('Thank You For Smoking', '1:32:07'), ('The Princess Bride', '1:38:38'),
            ('2001: A Space Odyssey', '2:28:51'), ('Bugonia', '1:58:19'), ('Call Me By Your Name', '2:12:00'),
            ('Eyes Wide Shut', '2:39:11'), ('Fantastic Mr. Fox', '1:26:44')]


def secs(hms):
    h, m, s = map(int, hms.split(':'))
    return h * 3600 + m * 60 + s


def load(folder):
    start = dt.datetime.fromisoformat(open(f'{folder}/start.txt').read().strip())
    summ = open(f'{folder}/summary.txt').read()
    end = dt.datetime.fromisoformat(summ.split('end')[1].split()[0])
    intents = []
    for r in csv.DictReader(open(f'{folder}/events.csv')):
        if r['kind'] == 'intent':
            p = json.loads(r['payload'])
            p['t'] = dt.datetime.fromisoformat(r['time'])
            intents.append(p)
    cmds = [r for r in csv.DictReader(open(f'{folder}/events.csv')) if r['kind'] == 'cmd']
    confs, overflows = [], 0
    for line in open(f'{folder}/voice_journal.txt', errors='replace'):
        if 'Wake word confidence' in line:
            confs.append(float(line.split('Wake word confidence ')[1].split(':')[0]))
        if 'overflow' in line:
            overflows += 1
    return start, end, intents, cmds, confs, overflows


def main():
    folder = sys.argv[1]
    start, end, intents, cmds, confs, overflows = load(folder)
    hours = (end - start).total_seconds() / 3600
    out = [f'# False-wake rerun by movie ({start:%b %d %H:%M} to {end:%H:%M}, {hours:.2f} h)', '',
           'Assumes the playlist ran back to back from the start time.', '',
           '| Movie | Watched (h) | Wakes | Wakes/h | Spoken replies | Commands run |', '|---|---|---|---|---|---|']
    t0 = 0
    for name, d in PLAYLIST:
        a, b = start + dt.timedelta(seconds=t0), start + dt.timedelta(seconds=t0 + secs(d))
        t0 += secs(d)
        if a >= end:
            break
        b2 = min(b, end)
        h = (b2 - a).total_seconds() / 3600
        w = [i for i in intents if a <= i['t'] < b2]
        ran = [i for i in w if i.get('result') == 'ok']
        out.append(f'| {name} | {h:.2f} | {len(w)} | {len(w)/h:.1f} | {len(w)} | {len(ran)} |')
    ran = [i for i in intents if i.get('result') == 'ok']
    kinds = {}
    for i in intents:
        kinds[i.get('result')] = kinds.get(i.get('result'), 0) + 1
    out += ['', f'Total wakes {len(intents)} ({len(intents)/hours:.2f}/h, pass <= 1/h: '
            f'{"PASS" if len(intents)/hours <= 1 else "FAIL"}); results {kinds}.',
            f'Commands run: {len(ran)}; cmd messages on the broker: {len(cmds)}.',
            f'Mic overflows: {overflows}.',
            f'Wake-word confidences logged: {len(confs)}; below 0.85 (ignored): {sum(c < 0.85 for c in confs)}; '
            f'values below 1.00: {sorted(c for c in confs if c < 1.0)}']
    for i in ran:
        out.append(f'- RAN {i["t"]:%H:%M:%S} "{i["text"]}" -> {i["action"]} {i.get("value")}')
    if len(sys.argv) > 2:
        d15 = sys.argv[2]
        s15 = dt.datetime.fromisoformat(open(f'{d15}/start.txt').read().strip())
        w15 = [r for r in csv.DictReader(open(f'{d15}/events.csv')) if r['kind'] == 'intent'
               and dt.datetime.fromisoformat(r['time']) < s15 + dt.timedelta(seconds=secs(PLAYLIST[0][1]))]
        ycse = start + dt.timedelta(seconds=secs(PLAYLIST[0][1]))
        w16 = [i for i in intents if i['t'] < min(ycse, end)]
        out += ['', f'You Can See Everything, first {PLAYLIST[0][1]}: Dec 15 old code {len(w15)} wakes; '
                f'this run {len(w16)} wakes.']
    text = '\n'.join(out) + '\n'
    open(f'{folder}/PER_MOVIE.md', 'w').write(text)
    print(text)


if __name__ == '__main__':
    main()
