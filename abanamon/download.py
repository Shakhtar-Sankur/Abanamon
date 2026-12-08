# Wait for the HyP3 jobs named abanamon-* and download the finished interferograms to products/<stack>/.
import os, pathlib
import hyp3_sdk

hyp3 = hyp3_sdk.HyP3(token=os.environ.get('EARTHDATA_TOKEN', 'set-by-proxy'))
for stack in ('asc012', 'dsc150'):
    batch = hyp3.find_jobs(name=f'abanamon-{stack}')
    print(f'{stack}: {len(batch)} jobs')
    batch = hyp3.watch(batch)
    out = pathlib.Path('products') / stack
    out.mkdir(parents=True, exist_ok=True)
    for f in batch.filter_jobs(succeeded=True, pending=False, running=False, failed=False).download_files(out):
        hyp3_sdk.util.extract_zipped_product(f)
    failed = batch.filter_jobs(succeeded=False, pending=False, running=False, failed=True)
    if len(failed):
        print(f'{stack}: {len(failed)} jobs failed:', [j.job_id for j in failed])
