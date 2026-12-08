# Download finished HyP3 jobs named abanamon-<stack> and keep only a crop over Kolkata.
# Each product is downloaded, cropped with clip.py's window, prepared for MintPy (prep_hyp3) and
# the full-size product is deleted at once, so ten years of data fits on a small disk.
import glob, os, shutil, subprocess, sys, tempfile, pathlib
import hyp3_sdk
sys.path.insert(0, os.path.dirname(__file__))
import clip

hyp3 = hyp3_sdk.HyP3(token=os.environ.get('EARTHDATA_TOKEN', 'set-by-proxy'))
prep = shutil.which('prep_hyp3.py') or os.path.join(os.path.dirname(sys.executable), 'prep_hyp3.py')

for stack in sys.argv[1:] or ('asc012', 'dsc048'):
    batch = hyp3.find_jobs(name=f'abanamon-{stack}')
    print(f'{stack}: {len(batch)} jobs')
    batch = hyp3.watch(batch, timeout=6 * 3600)
    have = {os.path.basename(d) for d in glob.glob(f'products_clip/{stack}/*')}
    todo = [j for j in batch.filter_jobs(succeeded=True, pending=False, running=False, failed=False)
            if j.files and j.files[0]['filename'].removesuffix('.zip') not in have]
    print(f'{stack}: {len(todo)} to fetch, {len(have)} already cropped')
    for k, job in enumerate(todo, 1):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            for z in job.download_files(tmp):
                d = hyp3_sdk.util.extract_zipped_product(z)
                out = clip.crop_product(str(d), f'products_clip/{stack}')
                subprocess.run([prep, *glob.glob(f'{out}/*.tif')], check=True, capture_output=True)
        if k % 25 == 0:
            print(f'{stack}: {k}/{len(todo)} cropped', flush=True)
    failed = batch.filter_jobs(succeeded=False, pending=False, running=False, failed=True)
    if len(failed):
        print(f'{stack}: {len(failed)} jobs failed:', [j.job_id for j in failed])
