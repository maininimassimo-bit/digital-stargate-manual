import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,sys.argv.pop(1))
import numpy as np
from astropy.coordinates import SkyCoord

root,catalog=map(Path,sys.argv[1:])
digest=sha256(catalog.read_bytes()).hexdigest()
if digest!="d2976d0ce4e7801258ba4d5b878f964e08a09e08ca307883dc10391a46b9f8ad":
    raise ValueError("Unexpected Gaia evidence")
with catalog.open(newline="",encoding="utf-8-sig") as f:
    entries=list(csv.DictReader(f))
ids=np.asarray([r["source_id"] for r in entries])
def col(key):
    return np.asarray([float(r[key]) if r[key] else np.nan for r in entries])
ra,dec,mag,pmra,pmdec,epoch=map(col,("ra","dec","phot_g_mean_mag","pmra","pmdec","ref_epoch"))
usable=(mag>=13)&(mag<=18)&np.isfinite(pmra+pmdec+epoch)&(np.hypot(pmra,pmdec)<=30)
coords=SkyCoord(ra,dec,unit="deg",frame="icrs")
xyz=coords.cartesian.xyz.value.T
pairs=[]
for eligible in np.array_split(np.flatnonzero(usable),16):
    chord=xyz[eligible]@xyz.T
    neighbors=chord>=np.cos(np.deg2rad(8/3600))
    close=(chord>=np.cos(np.deg2rad(3/3600))) & (chord<=np.cos(np.deg2rad(.5/3600)))
    for pos,b in zip(*np.nonzero(close),strict=True):
        a=eligible[pos]
        if a>=b or not usable[b] or int(neighbors[pos].sum())!=2:
            continue
        if int(np.count_nonzero(xyz@xyz[b]>=np.cos(np.deg2rad(8/3600))))!=2:
            continue
        def star(i):
            return dict(sourceId=ids[i].item(),ra=float(ra[i]),dec=float(dec[i]),g=float(mag[i]),
                        pmra=float(pmra[i]),pmdec=float(pmdec[i]),epoch=float(epoch[i]))
        midpoint=(xyz[a]+xyz[b])/2
        midpoint/=np.linalg.norm(midpoint)
        midpoint_ra=float(np.rad2deg(np.arctan2(midpoint[1],midpoint[0]))%360)
        midpoint_dec=float(np.rad2deg(np.arcsin(midpoint[2])))
        pairs.append(dict(stars=[star(a),star(b)],center=[midpoint_ra,midpoint_dec],
                          separationArcsec=float(coords[a].separation(coords[b]).arcsec)))
pairs.sort(key=lambda p:p["separationArcsec"])
result=dict(schema="BKL046_IC1805_GAIA_REAL_PAIR_ROSTER_V1",catalogSha256=digest,
            selection="Both Gaia G in [13,18], separation in [0.5,3] arcsec, proper motion <=30 mas/yr, and neither has a third Gaia source within 8 arcsec of itself.",
            pairs=pairs)
raw=(json.dumps(result,indent=2,sort_keys=True)+"\n").encode()
p=root/"candidati-gaia.json"
if p.exists() and p.read_bytes()!=raw:
    raise ValueError("Candidate replay differs")
if not p.exists():
    with p.open("xb") as f:
        f.write(raw)
print(json.dumps(dict(pairs=len(pairs),near=[sum(p["separationArcsec"]<=s for p in pairs) for s in (1,1.5,2,3)])))
