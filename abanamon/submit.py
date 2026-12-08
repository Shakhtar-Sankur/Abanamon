# Submit the interferograms in data/pairs.json to NASA's HyP3 service (Alaska Satellite Facility).
#
# Needs a free NASA Earthdata token. In a cloud environment with a network-secret proxy, save it as a network
# secret for host hyp3-api.asf.alaska.edu (header Authorization, value "Bearer <token>"); the
# proxy adds it to every request, so the placeholder token below is never sent. Elsewhere, set
# EARTHDATA_TOKEN in the shell.
#
#   python abanamon/submit.py            # show what would be submitted
#   python abanamon/submit.py --submit   # submit it
import argparse, json, os
import hyp3_sdk

ap = argparse.ArgumentParser()
ap.add_argument('--submit', action='store_true', help='actually submit (default: dry run)')
ap.add_argument('--stack', action='append', help='only these stacks (default: all)')
ap.add_argument('--looks', default='10x2', choices=['20x4', '10x2', '5x1'],
                help='multilooking: 10x2 gives about 40 m pixels')
args = ap.parse_args()

plan = json.load(open('data/pairs.json'))
plan = {k: v for k, v in plan.items() if not args.stack or k in args.stack}
jobs = [(stack, p) for stack, s in plan.items() for p in s['pairs']]
print(f'{len(jobs)} interferograms in the plan')
for stack, s in plan.items():
    print(f"  {stack}: {len(s['pairs'])} pairs over bursts {', '.join(s['bursts'])}")

hyp3 = hyp3_sdk.HyP3(token=os.environ.get('EARTHDATA_TOKEN', 'set-by-proxy'))
print('HyP3 credits remaining:', hyp3.check_credits())

# skip pairs already submitted under the same stack name (any status except failed)
def dates_of(granules):
    return sorted({g.split('_')[3][:8] for g in granules})[0]
done = set()
for stack in plan:
    for j in hyp3.find_jobs(name=f'abanamon-{stack}'):
        if j.status_code == 'FAILED':
            continue
        p = j.job_parameters
        done.add((stack, dates_of(p['reference']), dates_of(p['secondary'])))
key = lambda stack, p: (stack, p['ref'].replace('-', ''), p['sec'].replace('-', ''))
jobs = [(stack, p) for stack, p in jobs if key(stack, p) not in done]
print(f'{len(done)} pairs already submitted; {len(jobs)} new pairs to submit')
if not args.submit:
    print('dry run: add --submit to send the jobs')
    raise SystemExit

batch = hyp3_sdk.Batch()
for stack, p in jobs:
    batch += hyp3.submit_insar_isce_multi_burst_job(
        reference=p['ref_ids'], secondary=p['sec_ids'],
        name=f"abanamon-{stack}", apply_water_mask=True, looks=args.looks)
print(f'submitted {len(batch)} jobs; run abanamon/download.py when they finish')
