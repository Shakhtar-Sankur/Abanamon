# Phase 2: give each Mohanagar building the vertical rate of the ground it stands on.
# The vertical map (results/vertical_mm_yr.tif) has 40 m pixels, larger than most buildings, so neighbouring
# buildings share a value: this is the motion of the ground under and around a building, not of the building alone.
# For each footprint, the rate is the mean of the pixels it overlaps, weighted by overlap area, using only pixels
# reliable in both stacks. A building gets a reading only if at least half of its footprint lies on reliable pixels.
# Usage: python abanamon/buildings.py [../mohanagar]   (the Mohanagar checkout, for model/buildings.json and wards)
import csv, gzip, json, os, sys
import numpy as np
import pyproj
os.environ.setdefault('PROJ_DATA', pyproj.datadir.get_data_dir())
import shapely
from osgeo import gdal
gdal.UseExceptions()

MIN_COVER = 0.5      # share of the footprint that must lie on reliable pixels
SINKING = -3.0       # mm/yr relative to the city median, the same limit as the sinking patches in summary.json


def read_grid(path):
    ds = gdal.Open(path)
    x0, dx, _, y0, _, dy = ds.GetGeoTransform()
    return ds.GetRasterBand(1).ReadAsArray().astype(float), x0, y0, dx, dy


def footprints(path):
    # Mohanagar model/buildings.json: UTM 45N (EPSG:32645) rings, the first one the outline
    recs = json.load(open(path))
    polys = np.array([shapely.Polygon(r['xy'][0]) for r in recs], dtype=object)
    return recs, shapely.make_valid(polys)


def join(recs, polys, U, x0, y0, dx, dy):
    ok = np.isfinite(U)
    H, W = U.shape
    xmin, ymin, xmax, ymax = shapely.bounds(polys).T
    c0 = np.clip(((xmin - x0) // dx).astype(int), 0, W - 1); c1 = np.clip(((xmax - x0) // dx).astype(int), 0, W - 1)
    r0 = np.clip(((ymax - y0) // dy).astype(int), 0, H - 1); r1 = np.clip(((ymin - y0) // dy).astype(int), 0, H - 1)
    inside = (xmax > x0) & (xmin < x0 + W * dx) & (ymin < y0) & (ymax > y0 + H * dy)
    # every (building, pixel) pair whose boxes overlap
    bi, rr, cc = [], [], []
    for i in np.where(inside)[0]:
        R, C = np.mgrid[r0[i]:r1[i] + 1, c0[i]:c1[i] + 1]
        bi.append(np.full(R.size, i)); rr.append(R.ravel()); cc.append(C.ravel())
    bi, rr, cc = np.concatenate(bi), np.concatenate(rr), np.concatenate(cc)
    boxes = shapely.box(x0 + cc * dx, y0 + (rr + 1) * dy, x0 + (cc + 1) * dx, y0 + rr * dy)
    a = shapely.area(shapely.intersection(polys[bi], boxes))
    good = ok[rr, cc] & (a > 0)
    n = len(recs)
    area = shapely.area(polys)
    a_ok = np.bincount(bi[good], a[good], n)
    u_sum = np.bincount(bi[good], a[good] * U[rr[good], cc[good]], n)
    px = np.bincount(bi[good], minlength=n)
    cover = np.divide(a_ok, area, out=np.zeros(n), where=area > 0)
    rate = np.where((cover >= MIN_COVER) & (a_ok > 0), u_sum / np.maximum(a_ok, 1e-9), np.nan)
    return rate, np.clip(cover, 0, 1), px, inside


def main(moha='../mohanagar', res='results'):
    U, x0, y0, dx, dy = read_grid(f'{res}/vertical_mm_yr.tif')
    recs, polys = footprints(f'{moha}/model/buildings.json')
    rate, cover, px, inside = join(recs, polys, U, x0, y0, dx, dy)
    cen = shapely.centroid(polys)
    lon, lat = pyproj.Transformer.from_crs(32645, 4326, always_xy=True).transform(shapely.get_x(cen), shapely.get_y(cen))

    with gzip.open(f'{res}/buildings_vertical.csv.gz', 'wt', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'ward', 'source', 'height_m', 'lat', 'lon', 'vertical_mm_yr', 'reliable_cover', 'pixels'])
        for i, r in enumerate(recs):
            if inside[i]:
                w.writerow([r['id'], r['ward'], r['src'], r['h'], f'{lat[i]:.6f}', f'{lon[i]:.6f}',
                            '' if np.isnan(rate[i]) else f'{rate[i]:.1f}', f'{cover[i]:.2f}', int(px[i])])

    ward = np.array([r['ward'] for r in recs]); h = np.array([r['h'] or 0 for r in recs], float)
    in_kmc = inside & (ward > 0); has = in_kmc & np.isfinite(rate)
    rows = []
    for k in sorted(set(ward[in_kmc])):
        m = in_kmc & (ward == k); g = m & has
        rows.append(dict(ward=int(k), buildings=int(m.sum()), with_reading=int(g.sum()),
                         share_with_reading=round(g.sum() / m.sum(), 2),
                         median_vertical_mm_yr=round(float(np.median(rate[g])), 1) if g.any() else None,
                         share_sinking=round(float((rate[g] < SINKING).mean()), 3) if g.any() else None))
    with open(f'{res}/wards_vertical.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    s = dict(buildings_in_wards=int(in_kmc.sum()), with_reading=int(has.sum()),
             share_with_reading=round(float(has.sum() / in_kmc.sum()), 3),
             by_source={src: round(float(has[in_kmc & (np.array([r['src'] for r in recs]) == src)].mean()), 3)
                        for src in ('osm', 'google', 'microsoft')},
             sinking_limit_mm_yr=SINKING,
             buildings_on_sinking_ground=int((has & (rate < SINKING)).sum()),
             of_which_10m_or_taller=int((has & (rate < SINKING) & (h >= 10)).sum()),
             vertical_p5_p50_p95=[round(float(v), 1) for v in np.percentile(rate[has], [5, 50, 95])],
             wards_most_sinking=sorted([r for r in rows if r['with_reading'] >= 200],
                                       key=lambda r: r['median_vertical_mm_yr'])[:10],
             note='Rates are relative to the city median and describe the ground within about 40 m of a building, '
                  'not the building alone. They are not a safety rating.')
    json.dump(s, open(f'{res}/buildings_summary.json', 'w'), indent=1)
    plot_wards(f'{moha}/docs/data/wards144.geojson', rows, f'{res}/wards_vertical.png')
    print(json.dumps({k: v for k, v in s.items() if k != 'wards_most_sinking'}, indent=1))
    for r in s['wards_most_sinking']:
        print(r)


def plot_wards(geo, rows, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import PatchCollection
    from matplotlib.colors import LinearSegmentedColormap, Normalize
    from matplotlib.patches import Polygon as P
    cmap = LinearSegmentedColormap.from_list('div', ['#a8231f', '#e5484d', '#efefef', '#257de0', '#1a4f9c'])
    norm = Normalize(-4, 4)
    val = {r['ward']: r['median_vertical_mm_yr'] for r in rows}
    t = pyproj.Transformer.from_crs(4326, 32645, always_xy=True)
    patches, colors = [], []
    for f in json.load(open(geo))['features']:
        g = shapely.geometry.shape(f['geometry'])
        v = val.get(f['properties']['ward'])
        for p in getattr(g, 'geoms', [g]):
            xs, ys = t.transform(*np.asarray(p.exterior.coords)[:, :2].T)
            patches.append(P(np.c_[np.asarray(xs) / 1000, np.asarray(ys) / 1000]))
            colors.append(cmap(norm(v)) if v is not None else '#ffffff')
    fig, ax = plt.subplots(figsize=(6.4, 7.4), dpi=150)
    ax.add_collection(PatchCollection(patches, facecolor=colors, edgecolor='#ffffff', linewidth=0.6))
    ax.autoscale(); ax.set_aspect('equal'); ax.axis('off')
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, ax=ax, shrink=0.7, pad=0.01)
    cb.set_label('median vertical rate of buildings, mm/yr\n(relative to the city median)', color='#333333')
    cb.outline.set_visible(False)
    ax.set_title('Kolkata wards, ground motion under buildings, 2017-2026', fontsize=11, color='#222222', loc='left')
    ax.text(0, -0.02, 'Pale grey: moving with the city as a whole. Rates are relative, not absolute. Abanamon, Mohanagar.',
            transform=ax.transAxes, fontsize=7, color='#555555')
    fig.savefig(path, bbox_inches='tight'); plt.close(fig)


if __name__ == '__main__':
    main(*sys.argv[1:])
