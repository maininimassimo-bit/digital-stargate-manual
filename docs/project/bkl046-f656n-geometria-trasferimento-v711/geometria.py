"""Select independent F656N pairs using public association tables and header ranges."""
from collections import Counter
import hashlib
from itertools import combinations
import io
import json
from pathlib import Path
import runpy
import sys
import urllib.request
import warnings

sys.path.insert(0,sys.argv[2])
from astropy.io.fits import Header,getdata
from astropy.time import Time
from astropy.wcs import FITSFixedWarning,WCS
import numpy as np

FIELDS="b5df6e7c0acace25dcdeac1440ff8322815a618ddb7ac559a37bf1d3a99f1ff2"
PROFILE="5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659"
V710="2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206"
HEADER_LEN=57600

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def qualified_code(path,digest):
    if sha(path)!=digest:
        raise ValueError(f"Unexpected digest for {path.name}")
    return runpy.run_path(str(path))

def member(path):
    table=getdata(path,1)
    names=[str(row["MEMNAME"]).strip().lower() for row in table
           if str(row["MEMTYPE"]).strip().upper().startswith("EXP") and row["MEMPRSNT"]]
    if len(set(names))!=len(names) or not names:
        raise ValueError(f"Invalid membership for {path.name}")
    return names[0],len(names)

def header(folder,key,program):
    url=f"https://stpubdata.s3.amazonaws.com/hst/public/{key[:4]}/{key}/{key}_flc.fits"
    path=folder/f"{key}-flc.header"
    if not path.exists():
        req=urllib.request.Request(url,headers={"Range":f"bytes=0-{HEADER_LEN-1}"})
        with urllib.request.urlopen(req,timeout=25) as response:
            if response.status!=206 or not response.headers["Content-Range"].startswith(f"bytes 0-{HEADER_LEN-1}/"):
                raise ValueError(f"Range unavailable: {key}")
            raw=response.read(HEADER_LEN+1)
        if len(raw)!=HEADER_LEN:
            raise ValueError(f"Wrong header length: {key}")
        with path.open("xb") as stream:
            stream.write(raw)
    raw=path.read_bytes()
    if len(raw)!=HEADER_LEN:
        raise ValueError(f"Wrong header length: {key}")
    with io.BytesIO(raw) as stream:
        primary,detector=Header.fromfile(stream),Header.fromfile(stream)
    if (str(primary["ROOTNAME"]).lower()!=key or primary["PROPOSID"]!=program or primary["FILTER"]!="F656N"
            or primary["PCTECORR"]!="COMPLETE" or detector["EXTNAME"]!="SCI" or detector["CCDCHIP"]!=2):
        raise ValueError(f"Header identity mismatch: {key}")
    dims=(detector["NAXIS1"],detector["NAXIS2"])
    for k in list(detector):
        if k.startswith(("D2IM","CPDIS","DP1","DP2")):
            del detector[k]
    wcs=WCS(detector,naxis=2)
    if not wcs.has_celestial:
        raise ValueError("No celestial WCS")
    metadata=dict(date=primary["DATE-OBS"],mjd=primary["EXPSTART"],exptime=primary["EXPTIME"],
                  shape=dims,url=url,sha256=hashlib.sha256(raw).hexdigest())
    return wcs,dims,metadata

def project(stars,frame):
    wcs,(width,height),metadata=frame
    dt=Time(metadata["mjd"],format="mjd",scale="utc").jyear-2016
    ra,dec,pma,pmd,_,_=stars.T
    positions=np.column_stack((ra+pma*dt/(3_600_000*np.cos(np.deg2rad(dec))),dec+pmd*dt/3_600_000))
    xy=wcs.all_world2pix(positions,0,quiet=True)
    x,y=xy.T
    inside=(13<=x)&(x<width-13)&(13<=y)&(y<height-13)
    return xy,inside

def grid_overlap(first,second):
    wcs,(width,height),_=first
    target,(tw,th),_=second
    x,y=np.meshgrid(np.linspace(13,width-14,51),np.linspace(13,height-14,51))
    world=wcs.all_pix2world(np.column_stack((x.ravel(),y.ravel())),0)
    px,py=target.all_world2pix(world,0,quiet=True).T
    return int(np.count_nonzero((13<=px)&(px<tw-13)&(13<=py)&(py<th-13)))

def main(root,folder):
    fields_path=folder/"campi.json"
    if sha(fields_path)!=FIELDS:
        raise ValueError("Changed candidate field list")
    fields=json.loads(fields_path.read_bytes())
    profile=qualified_code(root/"BKL046-F656N-30Dor-profilo-stellare-v707/profili.py",PROFILE)
    select=qualified_code(root/"BKL046-F656N-NGC6440-intervalli-profilo-v710/verifica.py",V710)["catalogue"]
    output={}
    for name,item in fields.items():
        data=folder/f"{name}-gaia-response.json"
        gaia_sha=sha(data)
        ids,stars,total=select(data,gaia_sha)
        frames={}
        provenance={}
        for asn in item["asn"]:
            path=folder/f"{asn}-asn.fits"
            key,count=member(path)
            if key in frames:
                raise ValueError(f"Duplicate exposure: {key}")
            frames[key]=header(folder,key,item["program"])
            provenance[key]=dict(asn=asn,asnSha256=sha(path),nMembers=count,**frames[key][2])
        projected={key:project(stars,frame) for key,frame in frames.items()}
        candidates=[]
        for a,b in combinations(sorted(frames,key=lambda key:frames[key][2]["mjd"]),2):
            xy,seen=projected[b]
            shared=seen&projected[a][1]
            shared_count=int(shared.sum())
            counts=Counter(profile["split"](pos) for pos in xy[shared])
            by_split=[counts[i] for i in range(3)]
            candidates.append(dict(exposures=[a,b],common=shared_count,split=by_split,
                                   gridForward=grid_overlap(frames[a],frames[b]),
                                   gridReverse=grid_overlap(frames[b],frames[a]),
                                   leastSupportedSplit=min(by_split)))
        candidates.sort(key=lambda p:(-p["leastSupportedSplit"],-p["common"],p["exposures"]))
        output[name]=dict(gaiaTotal=total,gaiaEligible=len(ids),gaiaSha256=gaia_sha,
                          exposures=provenance,pairs=candidates)
    print(json.dumps(dict(schema="BKL046_F656N_GEOMETRY_SCREEN_V711",fieldsSha256=FIELDS,
                          ranking="max minimum split count then common count; no pixels, DQ or S/N",
                          gridPointsPerDirection=2601,fields=output,scientificClosures=0),
                     indent=2,allow_nan=False))

if __name__=="__main__":
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(__file__).parent)