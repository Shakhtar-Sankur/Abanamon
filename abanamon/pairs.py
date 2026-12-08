# Choose interferogram pairs (a small-baseline network) for the two Kolkata stacks.
import asf_search as asf, json, collections, datetime as dt
STACKS = {
  'asc012': ['012_023756_IW2', '012_023757_IW2', '012_023758_IW2'],
  'dsc150': ['150_320984_IW3', '150_320985_IW3'],
}
START, END, NEIGHBOURS = '2025-12-01', '2026-12-08', 3
plan = {}
for name, bursts in STACKS.items():
    per_date = collections.defaultdict(dict)
    for b in bursts:
        for r in asf.search(fullBurstID=b, polarization='VV', start=START, end=END):
            per_date[r.properties['startTime'][:10]][b] = r.properties['fileID']
    dates = sorted(d for d, m in per_date.items() if len(m) == len(bursts))  # every burst present
    pairs = []
    for i, d in enumerate(dates):
        for j in range(i + 1, min(i + 1 + NEIGHBOURS, len(dates))):
            ref, sec = dates[i], dates[j]
            pairs.append(dict(ref=ref, sec=sec, days=(dt.date.fromisoformat(sec) - dt.date.fromisoformat(ref)).days,
                              ref_ids=[per_date[ref][b] for b in bursts], sec_ids=[per_date[sec][b] for b in bursts]))
    plan[name] = dict(bursts=bursts, dates=dates, pairs=pairs)
    gaps = [(dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days for a, b in zip(dates, dates[1:])]
    print(f"{name}: {len(dates)} dates ({dates[0]} to {dates[-1]}), {len(pairs)} pairs, revisit gaps {min(gaps)}-{max(gaps)} days")
json.dump(plan, open('data/pairs.json', 'w'), indent=1)
print('jobs total:', sum(len(p['pairs']) for p in plan.values()))
