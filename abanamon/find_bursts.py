# List every Sentinel-1 burst over Kolkata Municipal Corporation for one year.
import asf_search as asf, collections, json
aoi='POLYGON((88.25 22.45,88.45 22.45,88.45 22.65,88.25 22.65,88.25 22.45))'
res=asf.geo_search(platform=[asf.PLATFORM.SENTINEL1], processingLevel=asf.PRODUCT_TYPE.BURST, intersectsWith=aoi,
                   start='2025-12-01', end='2026-12-08')
print('bursts found:',len(res))
g=collections.defaultdict(list)
for r in res:
    p=r.properties; b=p['burst']
    g[(p['pathNumber'],p['flightDirection'],b['fullBurstID'],b['subswath'])].append((p['startTime'][:10],p['platform']))
rows=[]
for k,v in sorted(g.items(), key=lambda kv:-len(kv[1])):
    dates=sorted(set(d for d,_ in v)); plats=collections.Counter(pl for _,pl in v)
    rows.append(dict(path=k[0],dir=k[1],burst=k[2],swath=k[3],n=len(dates),first=dates[0],last=dates[-1],platforms=dict(plats)))
for r in rows[:20]: print(r)
json.dump(rows,open('data/bursts.json','w'),indent=1)
