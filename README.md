# Abanamon · অবনমন

**Is the ground under Kolkata sinking, and under which buildings?** *Abanamon* (অবনমন) is Bengali for
subsidence. This project measures it from space, openly, building by building.

Status: **phase 1 in progress.** Nothing here is a result yet. A first-pass velocity map from one year of the
ascending stack exists; it is not published until the ascending and descending stacks agree.

## Why

Published studies show parts of Kolkata subsiding, with new zones west of the Hooghly linked to falling
groundwater ([Natural Hazards, 2023](https://ideas.repec.org/a/spr/nathaz/v118y2023i3d10.1007_s11069-023-06107-6.html);
[ISPRS Annals, 2026](https://isprs-annals.copernicus.org/articles/XI-3-2026/943/2026/)). Each is a one-off paper.
Abanamon aims to be open, reproducible and refreshed as new radar passes arrive, and to report motion per
building by joining it to the 340,581 buildings of [Mohanagar](https://github.com/Shakhtar-Sankur/Mohanagar).

## How (phase 1)

1. **Find the radar passes** (`abanamon/find_bursts.py`): Sentinel-1 bursts over the Kolkata Municipal Corporation
   area (open data, no login). Two stacks cover the whole area from two directions:
   ascending path 12 (bursts 023756-023758, IW2) and descending path 48 (bursts 101894-101895, IW1).
   Two look directions let vertical motion be separated from east-west motion.
2. **Choose the pairs** (`abanamon/pairs.py`): January 2017 to November 2026, thinned to about one date every
   12 days (293 ascending and 265 descending dates). Each date is paired with the next two, plus one pair about a
   year later, which ties the network across seasons: 848 + 767 = 1,615 interferograms (`data/pairs.json`).
3. **Make the interferograms** (`abanamon/submit.py`): NASA's free [HyP3](https://hyp3-docs.asf.alaska.edu/)
   service at the Alaska Satellite Facility (ISCE2 multi-burst InSAR, 40 m pixels, water mask on). Pairs already
   submitted are skipped. Needs a free NASA Earthdata token.
4. **Download and crop** (`abanamon/download.py`, `abanamon/clip.py`): each product is cropped at once to one fixed
   UTM window over the KMC area (521 x 559 pixels, about 21 x 22 km) and the full product is deleted, so ten years
   of data fits on a small disk.
5. **Time series** (`config/*.cfg`): line-of-sight displacement over time with
   [MintPy](https://github.com/insarlab/MintPy) (small-baseline inversion, unwrapping-error bridging,
   DEM-error correction, linear ramp removal).
6. **Check**: the ascending and descending stacks must agree where both see the ground; the subsidence zones
   reported in the studies above should appear. If they do not, phase 1 says so.

## Notes from the work so far

* The first descending stack chosen (path 150, IW3) covers under 3% of the KMC area; it was replaced by path 48.
* Weather-model correction (ERA5, GMAO) is not used. The whole window is about 21 km across, smaller than one
  weather-model cell (about 25 km), and the city is almost flat, so a model delay is nearly the same everywhere in
  the window and cancels when motion is measured against a reference point. The remaining atmospheric noise is
  small-scale turbulence, which no global model resolves; ten years of dates is the defence against it.
* Raw-SLC phase linking (JPL's Dolphin) was considered. ASF serves single bursts only to password logins, not
  tokens, so phase 1 uses HyP3 interferograms.

## What it will not claim

Abanamon reports measured motion with its uncertainty, in millimetres per year. It will not say a building
is safe or unsafe. Radar measures points that reflect strongly (roofs, walls, bare ground), not every
building, and one year of data is short for slow motion. Every number will come with the script that made it.

## Run

```
python -m venv venv && . venv/bin/activate
pip install -r requirements.txt     # MintPy also needs GDAL's Python bindings (conda-forge has both)
python abanamon/find_bursts.py      # optional: refreshes data/bursts.json
python abanamon/pairs.py            # optional: refreshes data/pairs.json
python abanamon/submit.py           # dry run: the plan, credits, pairs already submitted
python abanamon/submit.py --submit
python abanamon/download.py         # waits, downloads, crops, prepares for MintPy
cd work/asc012 && smallbaselineApp.py ../../config/asc012.cfg
```

## Data

Contains modified Copernicus Sentinel data (2017–2026), processed by ESA. Interferograms by ASF HyP3.
Licence: MIT.
