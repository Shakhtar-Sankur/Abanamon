# Abanamon · অবনমন

**Is the ground under Kolkata sinking, and under which buildings?** *Abanamon* (অবনমন) is Bengali for
subsidence. This project measures it from space, openly, building by building.

Status: **phases 1 and 2 done.** Phase 1: a city-wide vertical-motion map for 2017–2026, in which the
ascending and descending stacks agree. Phase 2: that map joined to every building of Mohanagar, with a summary
for each of the 144 wards (`results/`).

![Vertical ground motion in Kolkata, 2017-2026, relative to the city median](results/vertical_mm_yr.png)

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
7. **Vertical and east-west** (`abanamon/decompose.py`): the two look directions are combined pixel by pixel
   into vertical and east-west motion (`results/*.tif`, `results/summary.json`, `results/vertical_mm_yr.png`).

## Phase 1 result (2017–2026)

Ascending: 294 dates, 878 interferograms (667 kept after the coherence check). Descending: 266 dates,
792 interferograms (769 kept). All rates are **relative to the median of the city**: motion the whole area
shares is not visible here.

* **The two directions agree.** Where both see the ground (77% of the window), the ascending and descending
  rates correlate at 0.86 pixel by pixel and 0.94 after light smoothing. Independent orbits seeing the same
  pattern is the main check that it is ground motion and not noise.
* **The motion is almost all vertical.** East-west motion is within ±1.2 mm/yr for 90% of the area;
  vertical motion is between −3.8 and +2.5 mm/yr.
* **The pattern.** The old city along the river moves up to a few mm/yr less than the median. Sinking
  patches lie on the Howrah side west of the Hooghly and on the southern and eastern fringes, in line with
  the pattern the studies above describe. A point-by-point comparison with their numbers is still to do.

The largest patches sinking faster than the city median (5x5 median filter, below −3 mm/yr; full list in
`results/summary.json`; place names are approximate):

| Centre | Area | Vertical, mm/yr | Approximate place |
|---|---|---|---|
| 22.483 N, 88.418 E | 5.4 km² | −4.4 | south-eastern fringe |
| 22.539 N, 88.275 E | 1.9 km² | −4.5 | Howrah, west of the Hooghly |
| 22.456 N, 88.347 E | 1.6 km² | −3.7 | south |
| 22.610 N, 88.278 E | 1.4 km² | −3.8 | Liluah, Howrah |
| 22.458 N, 88.320 E | 1.1 km² | −3.7 | south-west |
| 22.600 N, 88.448 E | 0.9 km² | −5.2 | north-east, New Town side |

An earlier one-year run (Dec 2025 – Nov 2026, ascending only) showed about −20 to −30 mm/yr near
Belur–Liluah. **The ten-year data does not support that number.** Over ten years the Liluah patch sinks
about 4 mm/yr faster than the median; most of the one-year signal was seasonal or short-term motion and noise.

## Phase 2: buildings and wards

![Median ground motion under the buildings of each Kolkata ward, 2017-2026](results/wards_vertical.png)

`abanamon/buildings.py` takes each building outline in [Mohanagar](https://github.com/Shakhtar-Sankur/Mohanagar)
and averages the vertical rate of the 40 m pixels it overlaps, weighted by overlap and using only pixels
reliable in both directions. A building gets a reading when at least half of its outline lies on reliable pixels.

| | |
|---|---|
| Buildings in the 144 wards inside the map window | **334,563** (about 6,000 in the far south lie outside it) |
| Buildings with a reading | **323,611** (96.7%; mapped 97.9%, machine-traced about 95%) |
| Vertical rate, 5th / 50th / 95th percentile | −3.5 / +0.5 / +2.7 mm/yr, relative to the city median |
| Buildings on ground sinking faster than 3 mm/yr relative to the median | **22,499**, of which 3,285 are 10 m or taller |

By ward, the old city along the river and most central wards move up to a few mm/yr less than the median.
The wards whose buildings sink most are in the south-west along the river (wards 133–139, median −2.2 to
−3.1 mm/yr), the far south (142, −2.9) and the east (66 and 109, −2.4 and −2.3). Every ward has a value; at least 75% of
buildings have a reading in each.

Files: `results/buildings_vertical.csv.gz` (one row per building: id, ward, source, height, position,
vertical rate, share of the outline on reliable pixels, pixels used), `results/wards_vertical.csv`,
`results/buildings_summary.json`.

**What this is not.** A 40 m pixel is larger than most buildings, so neighbours share a value: the number
is the motion of the ground under and around a building, not of the building itself. It is relative to the
city median, and it is not a safety rating. Finding a single building that moves differently from its
neighbours needs full-resolution processing (phase 3).

## Notes from the work so far

* The first descending stack chosen (path 150, IW3) covers under 3% of the KMC area; it was replaced by path 48.
* Weather-model correction (ERA5, GMAO) is not used. The whole window is about 21 km across, smaller than one
  weather-model cell (about 25 km), and the city is almost flat, so a model delay is nearly the same everywhere in
  the window and cancels when motion is measured against a reference point. The remaining atmospheric noise is
  small-scale turbulence, which no global model resolves; ten years of dates is the defence against it.
* Raw-SLC phase linking (JPL's Dolphin) was considered. ASF serves single bursts only to password logins, not
  tokens, so phase 1 uses HyP3 interferograms.
* Nine ascending jobs from October–November 2022 failed at HyP3 (a timeout in NASA's catalogue service) and
  were resubmitted; all succeeded.
* HyP3 wrote no perpendicular baseline for one descending pair (20220828_20221003). That pair is left out
  (`config/dsc048.cfg`), and `abanamon/fix_bperp.py` fills its missing value from the rest of the network
  (fit within 8 mm), because MintPy builds per-date baselines from every pair.
* North-south motion cannot be measured: both orbits fly close to north-south. `decompose.py` ignores it.
* The uncertainty MintPy reports for a velocity (about 0.2 mm/yr here) assumes independent errors from date to
  date and is too optimistic. Differences under about 2 mm/yr between nearby places should not be read as real.

## What it will not claim

Abanamon reports measured motion with its uncertainty, in millimetres per year. It will not say a building
is safe or unsafe. Radar measures points that reflect strongly (roofs, walls, bare ground), not every
building. Rates are relative to the city median, not absolute; tying them to a GNSS station is future work.
Every number comes with the script that made it.

## Run

```
python -m venv venv && . venv/bin/activate
pip install -r requirements.txt     # MintPy also needs GDAL's Python bindings (conda-forge has both)
python abanamon/find_bursts.py      # optional: refreshes data/bursts.json
python abanamon/pairs.py            # optional: refreshes data/pairs.json
python abanamon/submit.py           # dry run: the plan, credits, pairs already submitted
python abanamon/submit.py --submit
python abanamon/download.py         # waits, downloads, crops, prepares for MintPy
cd work/asc012 && smallbaselineApp.py ../../config/asc012.cfg && cd ../..
cd work/dsc048 && smallbaselineApp.py ../../config/dsc048.cfg --dostep load_data && cd ../..
python abanamon/fix_bperp.py work/dsc048/inputs/ifgramStack.h5
cd work/dsc048 && smallbaselineApp.py ../../config/dsc048.cfg --start modify_network && cd ../..
python abanamon/decompose.py        # vertical and east-west, into results/
python abanamon/buildings.py ../mohanagar   # per building and per ward (needs a Mohanagar checkout with model/)
```

## Data

Contains modified Copernicus Sentinel data (2017–2026), processed by ESA. Interferograms by ASF HyP3.
Buildings and wards from Mohanagar: map data © OpenStreetMap contributors, ODbL; machine-traced buildings from
Google Open Buildings v3 (CC BY 4.0) and Microsoft Global ML Building Footprints (CDLA Permissive 2.0); ward
boundaries DataMeet, CC BY-SA. `results/buildings_vertical.csv.gz` is a derived database of OpenStreetMap data
and is shared under the ODbL. Code: MIT.
