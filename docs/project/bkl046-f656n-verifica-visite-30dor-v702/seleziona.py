"""Count geometrically eligible Gaia candidates before opening F656N image pixels."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

MAST_PIN="84ffb8a8f4b6ecc67a5c11d1408805eb71e2d5818d0f10f0bd434a4f822acb2d"


def catalogue(path):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=MAST_PIN:
        raise ValueError("Invalid Gaia snapshot")
    manifest=json.loads(raw)
    if manifest["status"]!="COMPLETE" or len(manifest["data"])!=4399:
        raise ValueError("Incomplete Gaia query")
    rows=manifest["data"]
    if len({r["source_id"] for r in rows})!=len(rows):
        raise ValueError("Repeated Gaia source")
    keys=("ra","dec","pmra","pmdec","phot_g_mean_mag","ruwe")
    tracks=np.array([[r[k] if r[k] is not None else np.nan for k in keys] for r in rows])
    ra,dec=np.deg2rad(tracks[:,:2].T)
    positions=np.column_stack((np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)))
    tree=cKDTree(positions)
    valid=np.isfinite(tracks).all(axis=1)&(tracks[:,4]>=14)&(tracks[:,4]<=20)&(tracks[:,5]<=1.4)
    threshold=2*np.sin(np.deg2rad(.7/3600)/2)
    selected=[]
    for i in np.flatnonzero(valid):
        neighbours=tree.query_ball_point(positions[i],threshold)
        if not any(j!=i and tracks[j,4]<=tracks[i,4]+2.5 for j in neighbours):
            selected.append(i)
    return [str(rows[i]["source_id"]) for i in selected],tracks[selected]


def project(stars,frame):
    wcs,(width,height),metadata=frame
    dt=Time(metadata["mjd"],format="mjd",scale="utc").jyear-2016
    ra,dec,pma,pmd,_,_=stars.T
    positions=np.column_stack((ra+pma*dt/(3_600_000*np.cos(np.deg2rad(dec))),dec+pmd*dt/3_600_000))
    x,y=wcs.all_world2pix(positions,0,quiet=True).T
    good=np.isfinite(x)&np.isfinite(y)&(x>13)&(y>13)&(x<width-14)&(y<height-14)
    return x,y,good


def main(work):
    ids,stars=catalogue(work/"gaia-mast-response.json")
    images={k:project(stars,geometry.header(work,k)) for k in geometry.HEADERS}
    counts={}
    for a,b in geometry.PAIRS:
        _,_,use=images[a]
        x,y,valid=images[b]
        shared=use&valid
        bx=x[shared].astype(int)//96
        by=y[shared].astype(int)//96
        split=((73856093*bx)^(19349663*by))%3
        counts[f"{a}_to_{b}"]=dict(common=int(shared.sum()),
            estimate=int((split==0).sum()),reserved=int((split==1).sum()),test=int((split==2).sum()))
    print(json.dumps(dict(schema="BKL046-F656N-30Dor-selection-v702",gaiaSha256=MAST_PIN,
                          candidateStars=len(ids),pairs=counts,scientificClosures=0),
                     indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io.fits import Header
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.spatial import cKDTree
    from types import SimpleNamespace
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    work=Path(sys.argv[1])
    import io
    ns=dict(__name__="geometry",np=np,WCS=WCS,Header=Header)
    exec(compile((work/"geometria.py").read_bytes(),"geometria.py","exec"),ns)
    geometry=SimpleNamespace(**ns)
    main(work)
