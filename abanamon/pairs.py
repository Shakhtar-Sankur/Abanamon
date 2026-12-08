# Choose interferogram pairs (a small-baseline network) for the two Kolkata stacks, January 2017 onward.
#
# Dates: every date on which all bursts of a stack were acquired, thinned to about one every 12 days
# (Sentinel-1B also flew in 2017-2021, giving 6-day passes; 12 days is enough for yearly motion).
# Pairs: each date with the next two kept dates, plus one pair about a year apart (365 +/- 24 days),
# which ties the network across seasons and makes slow motion easier to separate from seasonal swings.
import asf_search as asf, json, collections, datetime as dt

STACKS = {
  'asc012': ['012_023756_IW2', '012_023757_IW2', '012_023758_IW2'],
  # descending path 48 IW1 covers the whole KMC window (path 150 IW3 covers under 3%)
  'dsc048': ['048_101894_IW1', '048_101895_IW1'],
}
START, END = '2017-01-01', '2026-12-08'
NEXT, MIN_GAP, YEAR, YEAR_TOL = 2, 11, 365, 24
d = dt.date.fromisoformat

plan = {}
for name, bursts in STACKS.items():
    per_date = collections.defaultdict(dict)
    for b in bursts:
        for r in asf.search(fullBurstID=b, polarization='VV', start=START, end=END):
            per_date[r.properties['startTime'][:10]][b] = r.properties['fileID']
    full = sorted(x for x, m in per_date.items() if len(m) == len(bursts))
    dates = []
    for x in full:                                   # thin to about one date every 12 days
        if not dates or (d(x) - d(dates[-1])).days >= MIN_GAP:
            dates.append(x)
    pairs, seen = [], set()
    def add(i, j):
        if (i, j) in seen: return
        seen.add((i, j)); ref, sec = dates[i], dates[j]
        pairs.append(dict(ref=ref, sec=sec, days=(d(sec) - d(ref)).days,
                          ref_ids=[per_date[ref][b] for b in bursts], sec_ids=[per_date[sec][b] for b in bursts]))
    for i in range(len(dates)):
        for j in range(i + 1, min(i + 1 + NEXT, len(dates))):
            add(i, j)
        best = min(range(i + 1, len(dates)), key=lambda j: abs((d(dates[j]) - d(dates[i])).days - YEAR), default=None)
        if best is not None and abs((d(dates[best]) - d(dates[i])).days - YEAR) <= YEAR_TOL:
            add(i, best)
    gaps = [(d(b) - d(a)).days for a, b in zip(dates, dates[1:])]
    plan[name] = dict(bursts=bursts, dates=dates, pairs=pairs)
    print(f"{name}: {len(full)} full dates -> {len(dates)} kept ({dates[0]} to {dates[-1]}), {len(pairs)} pairs, "
          f"gaps {min(gaps)}-{max(gaps)} days, gaps over 48 days: {sum(g > 48 for g in gaps)}")
json.dump(plan, open('data/pairs.json', 'w'), indent=1)
print('pairs total:', sum(len(p['pairs']) for p in plan.values()))
