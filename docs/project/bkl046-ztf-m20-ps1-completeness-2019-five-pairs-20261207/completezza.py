"""Match a PS1 DR2 denominator to pinned single-frame ZTF PSF catalogs."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import numpy as np

ps1, depth, catalogs = map(Path, sys.argv[1:])
pins = {
 "ps1": "607fd6fda178c9ff7ded33fac9d0d8a23079d6ea43f064964971dd9e19952c53",
 "depth": "21407fcfa50cfdcb884e33fdde53fc14d6f6261600c6490c51461be83dea1781",
 "20190701306447":"1a5c87815722d5ebf7529023a6bf1e01360c38c8114cd3c7bc9e6b2360cbf4dd",
 "20190710274016":"d2f74f6be5f252597f254306c44f55f132166900e22689d04d7fbe8760736125",
 "20190712290220":"f9d01cfc7506f298d78cabd68025340d33a7cd0fec443714935f4968c6ea52a3",
 "20190724235856":"c4b4d3e32c433535704380c52fd7dc18ea58db71c0e54decf75e99fa31a7120a",
 "20190804272882":"8eacdc5c4013fda987760b4c9fd9a4bc26218b88cbd7bb7db7202853eed72c7d",
 "20190808236400":"7b41b9cd12594a28b976a1173a1a11af5fc37b8fe60ecdf0e1e17c8d3094ba75",
}
pins.update({"20190620354757":"52d5cb4519b1f3e97f1d82499161f034f7ac5f31596506611c9b82b3bb92d4ee","20190702279688":"e0c3421488a31539db4f90d444829e946369713e5e9b22c8fac939f201d1e4ae","20190721315556":"e45de9c823b0e7a156e582917962c3aa07f08a96c3b9537778bff2aa29f24c4d","20190802258692":"2a21b6260be91c86773e311e28027e26650e0cc29a278c180c5fc06f4266c367"})
def pinned(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"{path.name}: wrong bytes")
    return raw

def tangent(ra,dec):
    return np.column_stack(((ra-269.86)*np.cos(np.deg2rad(-24.78))*3600,(dec+24.78)*3600))

def grid(points,radius):
    cells=defaultdict(list)
    for i,cell in enumerate(np.floor(points/radius).astype(int)):
        cells[tuple(cell)].append(i)
    return cells

def neighbor_ids(point,points,cells,radius):
    x,y=np.floor(point/radius).astype(int)
    return [i for a in range(x-1,x+2) for b in range(y-1,y+2)
            for i in cells.get((a,b),()) if np.sum((points[i]-point)**2)<=radius**2]

def unique_matches(reference,detected,radius,shift=(0,0)):
    cells=grid(detected,radius)
    proposed={}
    for i,p in enumerate(reference+shift):
        candidates=neighbor_ids(p,detected,cells,radius)
        if len(candidates)==1:
            proposed[i]=candidates[0]
    count=Counter(proposed.values())
    return {i:j for i,j in proposed.items() if count[j]==1}

rows=list(csv.DictReader(StringIO(pinned(ps1,"ps1").decode("utf-8-sig"))))
assert len(rows)<100000 and len(rows)==len({r["objID"] for r in rows})
keys=("raMean","decMean","rMeanPSFMag","rMeanPSFMagErr","rMeanKronMag","nr")
ra,dec,mag,error,kron,nr=(np.array([float(r[k]) if r[k] else np.nan for r in rows]) for k in keys)
points=tangent(ra,dec)
isolation=grid(points,3.)
rough=(np.sum(points**2,axis=1)<=(.17*3600)**2)&(mag>=15)&(mag<21)&(error>0)&(error<=.05)&(abs(mag-kron)<=.15)&(nr>=2)
indices=[i for i in np.flatnonzero(rough) if len(neighbor_ids(points[i],points,isolation,3.))==1]
reference=points[indices]
magnitudes=mag[indices]
bins=[(15,17),(17,18),(18,18.5),(18.5,19),(19,19.5),(19.5,20),(20,20.5),(20.5,21)]
bin_ids=[set(np.flatnonzero((magnitudes>=lo)&(magnitudes<hi))) for lo,hi in bins]

def load(visit):
    ref=visit["ref"]
    name=f"ztf_{ref}_000282_zr_c08_o_q1_psfcat.fits"
    with fits.open(BytesIO(pinned(catalogs/name,ref))) as f:
        f.verify("exception")
        hdr=f[0].header
        if tuple(hdr[k] for k in ("FIELDID","CCDID","QID"))!=(282,8,1) or abs(hdr["MAGZP"]-visit["zpMag"]) > 1e-8:
            raise ValueError(f"{ref}: FITS does not match the pinned exposure and log")
        a=f[1].data
        keep=np.isfinite(a["ra"])&np.isfinite(a["dec"])&np.isfinite(a["snr"])&(a["snr"]>0)
        coords=tangent(a["ra"][keep],a["dec"][keep])
        return coords,a["snr"][keep],a["flags"][keep]

result=[]
for pair in json.loads(pinned(depth,"depth"))["pairs"]:
    refs=[pair[s]["ref"] for s in ("bright","dark")]
    item=dict(bright=refs[0],dark=refs[1],missing=[ref for ref in refs if ref not in pins])
    result.append(item)
    if item["missing"]:
        continue
    levels={}
    for radius in (.7,1.0,1.3):
        selections=[]
        for side in ("bright","dark"):
            coords,snr,flags=load(pair[side])
            matched=unique_matches(reference,coords,radius)
            selections.append(dict(matched=set(matched),snr5={i for i,j in matched.items() if snr[j]>=5},
                                   cleanSnr5={i for i,j in matched.items() if snr[j]>=5 and flags[j]==0},
                                   east=set(unique_matches(reference,coords,radius,(10,0))),
                                   west=set(unique_matches(reference,coords,radius,(-10,0)))))
        levels[str(radius)]=[dict(magRange=span,reference=len(group),
                                  **{side:{k:len(v&group) for k,v in selection.items()}
                                     for side,selection in zip(("bright","dark"),selections)})
                             for span,group in zip(bins,bin_ids)]
    item["counts"]=levels
print(json.dumps(dict(schema="BKL046_ZTF_M20_PS1_RECOVERY_2019_V1",pins=pins,
                      sourceRows=len(rows),referenceRows=len(reference),pairs=result,
                      nativeExecutions=0,scientificClosures=0),sort_keys=True,indent=2))

