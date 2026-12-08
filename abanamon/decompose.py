# Combine the ascending and descending MintPy velocities into vertical and east-west motion.
# Both stacks share one grid (abanamon/clip.py), so pixels line up. Only pixels reliable in both
# (MintPy temporal-coherence mask) are used. Each line-of-sight velocity is first referenced to the
# median of those pixels, so every result is motion relative to the city as a whole.
# North-south motion cannot be measured: both orbits fly close to north-south, so it is left out.
# Usage: python abanamon/decompose.py [work/asc012 work/dsc048 results]
import json, os, sys
import h5py
import numpy as np
import pyproj
os.environ.setdefault('PROJ_DATA', pyproj.datadir.get_data_dir())
from osgeo import gdal, osr
from scipy import ndimage
gdal.UseExceptions()


def load(w):
    v = h5py.File(f'{w}/velocity.h5', 'r')
    g = h5py.File(f'{w}/inputs/geometryGeo.h5', 'r')
    return dict(v=v['velocity'][:] * 1000.0,                       # m/yr -> mm/yr, + = towards the satellite
                m=h5py.File(f'{w}/maskTempCoh.h5', 'r')['mask'][:].astype(bool),
                inc=np.deg2rad(g['incidenceAngle'][:]), az=np.deg2rad(g['azimuthAngle'][:]),
                a=dict(v.attrs))


def unit(d):
    # MintPy convention (utils0.get_unit_vector4component_of_interest): LOS = e*ve + n*vn + u*vu
    return -np.sin(d['inc']) * np.sin(d['az']), np.cos(d['inc'])


def write_tif(path, arr, a):
    x0, y0, dx, dy = (float(a[k]) for k in ('X_FIRST', 'Y_FIRST', 'X_STEP', 'Y_STEP'))
    ds = gdal.GetDriverByName('GTiff').Create(path, arr.shape[1], arr.shape[0], 1, gdal.GDT_Float32,
                                              options=['COMPRESS=DEFLATE'])
    ds.SetGeoTransform((x0, dx, 0, y0, 0, dy))
    srs = osr.SpatialReference(); srs.ImportFromEPSG(int(a['EPSG']))
    ds.SetProjection(srs.ExportToWkt())
    b = ds.GetRasterBand(1); b.WriteArray(arr.astype('float32')); b.SetNoDataValue(float('nan'))
    ds = None


def patches(U, ok, a, limit=-3.0, min_px=200):
    """Connected areas where the smoothed vertical rate is below limit (mm/yr)."""
    x0, y0, dx, dy = (float(a[k]) for k in ('X_FIRST', 'Y_FIRST', 'X_STEP', 'Y_STEP'))
    to_ll = pyproj.Transformer.from_crs(int(a['EPSG']), 4326, always_xy=True)
    s = ndimage.median_filter(np.where(ok, U, np.nan), 5)
    lab, n = ndimage.label((s < limit) & ok)
    out = []
    for i in range(1, n + 1):
        rr, cc = np.where(lab == i)
        if len(rr) < min_px:
            continue
        lon, lat = to_ll.transform(x0 + (cc.mean() + 0.5) * dx, y0 + (rr.mean() + 0.5) * dy)
        out.append(dict(lat=round(lat, 3), lon=round(lon, 3), area_km2=round(len(rr) * abs(dx * dy) / 1e6, 2),
                        vertical_mm_yr=round(float(np.median(U[lab == i])), 1)))
    return sorted(out, key=lambda p: -p['area_km2'])


def plot(path, U, a, title):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    # diverging: red = sinking, blue = rising, neutral grey = moving with the city
    cmap = LinearSegmentedColormap.from_list('div', ['#a8231f', '#e5484d', '#efefef', '#257de0', '#1a4f9c'])
    cmap.set_bad('#ffffff')
    x0, y0, dx, dy = (float(a[k]) for k in ('X_FIRST', 'Y_FIRST', 'X_STEP', 'Y_STEP'))
    ext = [x0 / 1000, (x0 + dx * U.shape[1]) / 1000, (y0 + dy * U.shape[0]) / 1000, y0 / 1000]
    fig, ax = plt.subplots(figsize=(7, 7.4), dpi=150)
    im = ax.imshow(U, cmap=cmap, vmin=-6, vmax=6, extent=ext, interpolation='nearest')
    cb = fig.colorbar(im, ax=ax, shrink=0.8, pad=0.02)
    cb.set_label('vertical motion relative to the city median (mm/yr)', color='#333333')
    cb.outline.set_visible(False)
    ax.set_title(title, fontsize=11, color='#222222', loc='left')
    ax.set_xlabel('UTM 45N easting (km)', color='#555555'); ax.set_ylabel('UTM 45N northing (km)', color='#555555')
    for s in ax.spines.values():
        s.set_color('#cccccc')
    ax.tick_params(colors='#555555', labelsize=8)
    ax.text(0, -0.14, 'White: not reliable in both directions (water, vegetation, change). '
            'Sentinel-1, ASF HyP3, MintPy.', transform=ax.transAxes, fontsize=7, color='#555555')
    fig.savefig(path, bbox_inches='tight'); plt.close(fig)


def main(asc='work/asc012', dsc='work/dsc048', out='results'):
    A, D = load(asc), load(dsc)
    for k in ('X_FIRST', 'Y_FIRST', 'WIDTH', 'LENGTH', 'EPSG'):
        if A['a'][k] != D['a'][k]:
            sys.exit(f'stacks are not on the same grid ({k})')
    ok = A['m'] & D['m'] & np.isfinite(A['v']) & np.isfinite(D['v'])
    la = A['v'] - np.median(A['v'][ok])
    ld = D['v'] - np.median(D['v'][ok])
    (ea, ua), (ed, ud) = unit(A), unit(D)
    det = ea * ud - ed * ua
    E = (la * ud - ld * ua) / det
    U = (ea * ld - ed * la) / det
    E[~ok] = np.nan; U[~ok] = np.nan

    sm = lambda x: ndimage.uniform_filter(np.where(ok, x, 0), 9) / np.maximum(ndimage.uniform_filter(ok * 1.0, 9), 1e-6)
    span = f"{A['a']['START_DATE']}-{A['a']['END_DATE']}"
    stats = dict(
        period_ascending=span, period_descending=f"{D['a']['START_DATE']}-{D['a']['END_DATE']}",
        reliable_fraction=dict(ascending=round(float(A['m'].mean()), 3), descending=round(float(D['m'].mean()), 3),
                               both=round(float(ok.mean()), 3)),
        asc_dsc_correlation=dict(raw=round(float(np.corrcoef(la[ok], ld[ok])[0, 1]), 2),
                                 smoothed_9px=round(float(np.corrcoef(sm(la)[ok], sm(ld)[ok])[0, 1]), 2)),
        vertical_mm_yr_p5_p50_p95=[round(float(v), 1) for v in np.nanpercentile(U, [5, 50, 95])],
        east_west_mm_yr_p5_p50_p95=[round(float(v), 1) for v in np.nanpercentile(E, [5, 50, 95])],
        note='All rates are relative to the median of pixels reliable in both stacks. North-south motion is ignored.',
        sinking_patches=patches(U, ok, A['a']))
    os.makedirs(out, exist_ok=True)
    write_tif(f'{out}/vertical_mm_yr.tif', U, A['a'])
    write_tif(f'{out}/east_west_mm_yr.tif', E, A['a'])
    json.dump(stats, open(f'{out}/summary.json', 'w'), indent=1)
    plot(f'{out}/vertical_mm_yr.png', U, A['a'], f'Kolkata, vertical ground motion {span[:4]}-{span[9:13]}')
    print(json.dumps(stats, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
