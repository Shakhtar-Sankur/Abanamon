# Abanamon · অবনমন

**Is the ground under Kolkata sinking, and under which buildings?** *Abanamon* (অবনমন) is Bengali for
subsidence. This project measures it from space, openly, building by building.

Status: **phase 1 in progress.** Nothing here is a result yet.

## Why

Published studies show parts of Kolkata subsiding, with new zones west of the Hooghly linked to falling
groundwater ([Natural Hazards, 2023](https://ideas.repec.org/a/spr/nathaz/v118y2023i3d10.1007_s11069-023-06107-6.html);
[ISPRS Annals, 2026](https://isprs-annals.copernicus.org/articles/XI-3-2026/943/2026/)). Each is a one-off paper.
Abanamon aims to be open, reproducible and refreshed as new radar passes arrive, and to report motion per
building by joining it to the 340,581 buildings of [Mohanagar](https://github.com/Shakhtar-Sankur/Mohanagar).

## How (phase 1: proof of concept)

1. **Find the radar passes** (`abanamon/find_bursts.py`): every Sentinel-1 burst over the Kolkata Municipal
   Corporation area from December 2025 to December 2026 (open data, no login).
   Two stacks cover the city: ascending path 12 (3 bursts, 31 dates, 7 to 12 days apart) and descending
   path 150 (2 bursts, 31 dates). Two look directions let vertical motion be separated from east-west motion.
2. **Choose the pairs** (`abanamon/pairs.py`): each date paired with its next three, a small-baseline network
   of 87 + 87 = 174 interferograms (`data/pairs.json`).
3. **Make the interferograms** (`abanamon/submit.py`, `abanamon/download.py`): processed by NASA's free
   [HyP3](https://hyp3-docs.asf.alaska.edu/) service at the Alaska Satellite Facility (ISCE2 multi-burst
   InSAR, water mask on). Needs a free NASA Earthdata token.
4. **Time series** (next): line-of-sight displacement over time with
   [MintPy](https://github.com/insarlab/MintPy), the standard open-source small-baseline tool.
5. **Check** (next): do the subsidence zones reported in the studies above appear? Both look directions must
   agree where they overlap. If they do not appear, phase 1 says so.

## What it will not claim

Abanamon reports measured motion with its uncertainty, in millimetres per year. It will not say a building
is safe or unsafe. Radar measures points that reflect strongly (roofs, walls, bare ground), not every
building, and one year of data is short for slow motion. Every number will come with the script that made it.

## Run

```
python -m venv venv && . venv/bin/activate
pip install -r requirements.txt
python abanamon/find_bursts.py      # optional: refreshes data/bursts.json
python abanamon/pairs.py            # optional: refreshes data/pairs.json
python abanamon/submit.py           # dry run, shows the plan and HyP3 credits
python abanamon/submit.py --submit
python abanamon/download.py
```

## Data

Contains modified Copernicus Sentinel data (2025–2026), processed by ESA. Interferograms by ASF HyP3.
Licence: MIT.
