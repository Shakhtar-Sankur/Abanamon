# Fill missing perpendicular baselines in a MintPy ifgramStack.h5.
# HyP3 sometimes writes "Baseline: nan" for a pair. MintPy then stops in modify_network, even when the pair
# is excluded, because it builds the per-date baselines from every pair. Baselines add up along the network
# (B12 = B2 - B1), so each missing value is solved from all the other pairs by least squares.
# Usage: python abanamon/fix_bperp.py work/<stack>/inputs/ifgramStack.h5
import sys
import h5py
import numpy as np


def fill(path):
    with h5py.File(path, 'r+') as f:
        pairs = [f'{a.decode()}_{b.decode()}' for a, b in f['date'][:]]
        bp = f['bperp'][:].astype(float)
        bad = np.where(~np.isfinite(bp))[0]
        if not len(bad):
            print('no missing baselines')
            return
        dates = sorted({d for p in pairs for d in p.split('_')})
        ix = {d: i for i, d in enumerate(dates)}
        ok = np.where(np.isfinite(bp))[0]
        A = np.zeros((len(ok), len(dates)))
        for r, i in enumerate(ok):
            a, b = pairs[i].split('_')
            A[r, ix[a]], A[r, ix[b]] = -1, 1
        x, _, rank, _ = np.linalg.lstsq(A[:, 1:], bp[ok], rcond=None)   # first date is the reference
        if rank < len(dates) - 1:
            sys.exit('network is not connected without the missing pairs; exclude them instead')
        rms = np.sqrt(np.mean((A[:, 1:] @ x - bp[ok]) ** 2))
        B = np.r_[0.0, x]
        for i in bad:
            a, b = pairs[i].split('_')
            bp[i] = B[ix[b]] - B[ix[a]]
            print(f'{pairs[i]}: bperp filled = {bp[i]:.2f} m')
        print(f'network fit rms {rms:.3f} m from {len(ok)} pairs')
        f['bperp'][:] = bp.astype(f['bperp'].dtype)


if __name__ == '__main__':
    fill(sys.argv[1])
