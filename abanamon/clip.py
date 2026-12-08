# Crop every HyP3 product of a stack to one fixed UTM window over Kolkata, so all share the same grid.
# Writes products_clip/<stack>/<product>/<files>; the original products are left untouched.
import glob, os, shutil, sys
import pyproj
os.environ.setdefault('PROJ_DATA', pyproj.datadir.get_data_dir())
from osgeo import gdal, osr
gdal.UseExceptions()
from pyproj import Transformer

LAT0, LAT1, LON0, LON1 = 22.45, 22.65, 88.25, 88.45      # Kolkata Municipal Corporation area
KEEP = ('unw_phase', 'corr', 'conncomp', 'dem', 'lv_theta', 'lv_phi', 'water_mask')
PIX = 40.0

def window(epsg):
    t = Transformer.from_crs(4326, epsg, always_xy=True)
    xs, ys = zip(*[t.transform(lo, la) for lo in (LON0, LON1) for la in (LAT0, LAT1)])
    snap = lambda v, up: (int(v // PIX) + (1 if up else 0)) * PIX
    return snap(min(xs), False), snap(max(ys), True), snap(max(xs), True), snap(min(ys), False)


_WIN = {}
def _window_for(tif):
    srs = osr.SpatialReference(wkt=gdal.Open(tif).GetProjection())
    srs.AutoIdentifyEPSG()
    epsg = int(srs.GetAuthorityCode(None))
    if epsg not in _WIN:
        _WIN[epsg] = window(epsg)
    return epsg, _WIN[epsg]

def crop_product(d, out_root):
    """Crop one extracted HyP3 product directory into out_root/<product>/ and return that path."""
    epsg, win = _window_for(glob.glob(f'{d}/*_unw_phase.tif')[0])
    out = os.path.join(out_root, os.path.basename(d.rstrip('/')))
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(f'{d}/*.tif'):
        if any(f.endswith(f'_{k}.tif') for k in KEEP):
            gdal.Translate(os.path.join(out, os.path.basename(f)), f, projWin=win, creationOptions=['COMPRESS=DEFLATE'])
    for f in glob.glob(f'{d}/*.txt'):
        if not f.endswith('README.md.txt'):
            shutil.copy(f, out)
    return out

if __name__ == '__main__':
    for stack in sys.argv[1:] or ('asc012', 'dsc048'):
        prods = sorted(d for d in glob.glob(f'products/{stack}/*') if os.path.isdir(d))
        for d in prods:
            crop_product(d, f'products_clip/{stack}')
        print(f'{stack}: {len(prods)} products cropped')
