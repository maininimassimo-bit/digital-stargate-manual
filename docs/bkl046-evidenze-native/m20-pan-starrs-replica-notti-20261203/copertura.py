from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
from urllib.parse import urlencode
from urllib.request import urlopen


HOST = "https://ps1images.stsci.edu/cgi-bin"
from math import atan2, cos, degrees, hypot, radians, sin


def tangent_position(anchor, dx, dy):
    ra,dec=map(radians,anchor)
    x,y=map(radians,(dx,dy))
    q=cos(dec)-y*sin(dec)
    return degrees(ra+atan2(x,q))%360,degrees(atan2(sin(dec)+y*cos(dec),hypot(q,x)))


OUTER=(270.2856210503295,-23.206966123595173)
POSITIONS={
    "center":(270.53042606668174,-22.98215669016691),
    "outer01":tangent_position(OUTER,-21*.6/257,0),
    "outer11":OUTER,
}

SIZE = 800


def get(url, maximum):
    with urlopen(url, timeout=22) as reply:
        raw = reply.read(maximum+1)
    if len(raw)>maximum:
        raise ValueError(f"Oversize response {url}")
    return raw


def listing(label, pos):
    ra,dec = pos
    url = HOST+"/ps1filenames.py?"+urlencode(dict(ra=ra,dec=dec,filters="r",
          type="stack,stack.mask,stack.wt,warp,warp.mask,warp.wt"))
    raw = get(url, 4*1024*1024)
    header,*body = raw.decode("ascii").splitlines()
    if header.split() != "projcell subcell ra dec filter mjd type filename shortname badflag".split():
        raise ValueError("Unexpected MAST image list")
    bundle = defaultdict(dict)
    for line in body:
        row = dict(zip(header.split(),line.split(),strict=True))
        if row["filter"]!="r" or row["badflag"]!="0":
            continue
        category,_,kind = row["type"].partition(".")
        key = category if category=="stack" else row["mjd"]
        bundle[key].setdefault(kind or "sci",[]).append(row)
    usable = {k:{tag:rows[0] for tag,rows in v.items()}
              for k,v in bundle.items() if set(v)=={"sci","mask","wt"} and all(len(r)==1 for r in v.values())}
    return dict(label=label, url=url, sha256=sha256(raw).hexdigest(),
                completeProducts=sorted(usable), rows=len(body)),usable,raw


def asset(item):
    label,key,kind,row = item
    location = row["filename"]
    match = re.fullmatch(r"/rings\.v3\.skycell/\d+/\d+/[\w.]+\.fits",location)
    if not match or Path(location).name!=row["shortname"]:
        raise ValueError(f"Unrecognised PS1 file {location}")
    ra,dec = POSITIONS[label]
    url=HOST+"/fitscut.cgi?"+urlencode(dict(ra=ra,dec=dec,size=SIZE,format="fits",red=location))
    raw=get(url, 12*1024*1024)
    if not raw.startswith(b"SIMPLE  =") or len(raw)%2880:
        raise ValueError(f"Invalid primary FITS bytes {url}")
    name=f"{label}-{key}-{kind}.fits"
    return dict(file=name,bytes=len(raw),sha256=sha256(raw).hexdigest(),source=url,
                label=label,epoch=key,kind=kind,listed=row),raw


def main():
    directory = Path(sys.argv[1])
    runtime = Path(sys.argv[2])
    sys.path.insert(0,str(runtime))
    from io import BytesIO
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    replay=sys.argv[4:]==["--replay"]
    if sys.argv[4:] and not replay:
        raise ValueError("Unexpected coverage option")
    draft=json.loads((directory/"copertura-rimanente.json").read_bytes()) if replay else None
    listings=None if replay else {k:listing(k,v) for k,v in POSITIONS.items()}
    explored={"55355.45279","55823.23964","56068.49522"}
    if replay:
        requests=[(region,key,"sci",entry["asset"]["listed"])
                  for key,regions in draft["results"].items() for region,entry in regions.items()]
    else:
        shared=set.intersection(*(set(rows)-{"stack"} for _,rows,_ in listings.values()))
        remaining=sorted(shared-explored,key=float)
        requests=[(region,key,"sci",listings[region][1][key]["sci"]) for key in remaining for region in POSITIONS]

    def grid(region):
        outer=region.startswith("outer")
        size=63 if outer else 21
        x,y=[v.ravel() for v in np.meshgrid(np.arange(size),np.arange(size))]
        if outer:
            a,b=map(int,region[-2:])
            mask=(x//21==a)&(y//21==b)
            x,y=x[mask],y[mask]
        w=WCS(naxis=2)
        w.wcs.crval=(270.2856210503295,-23.206966123595173) if outer else POSITIONS["center"]
        w.wcs.cdelt=[1,1]
        w.wcs.crpix=[1,1]
        w.wcs.ctype=["RA---TAN","DEC--TAN"]
        sky=w.pixel_to_world((x-size//2)*(.6/257),(y-size//2)*(.6/257)).icrs
        return sky,x%21,y%21

    grids={region:grid(region) for region in POSITIONS}

    baseline_bytes=(Path(sys.argv[3])/"punti-DECam.json").read_bytes()
    baseline_sha="03610516699fa947941c38c7bd251af0a58365b4c7314c9c92e7db68b27172aa"
    if sha256(baseline_bytes).hexdigest()!=baseline_sha:
        raise ValueError("Archived DECam point grid differs")
    baseline=json.loads(baseline_bytes)["fields"]
    support={}
    for region in POSITIONS:
        outer=region.startswith("outer")
        older=baseline["outer" if outer else "center"]
        good=np.isfinite(np.asarray(next(iter(older["epochs"].values()))[1],dtype=float))
        if outer:
            a,b=map(int,region[-2:])
            good=good[(np.asarray(older["x"])//21==a)&(np.asarray(older["y"])//21==b)]
        support[region]=good


    def survey(item):
        region,epoch,_,_=item
        if replay:
            info=draft["results"][epoch][region]["asset"]
            raw=(directory/info["file"]).read_bytes()
            if sha256(raw).hexdigest()!=info["sha256"]:
                raise ValueError("Cached science bytes differ")
        else:
            info,raw=asset(item)
        sky,gx,gy=grids[region]
        with fits.open(BytesIO(raw)) as f:
            im=f[0]
            if str(im.header.get("FPA.FILTER","")).split(".")[0]!="r" or im.shape!=(SIZE,SIZE):
                raise ValueError(f"Different cutout geometry {region} {epoch}")
            x,y=WCS(im.header).celestial.world_to_pixel(sky)
            ids=np.flatnonzero(np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&(x<SIZE-1)&(y<SIZE-1))
            ix,iy=np.floor(x[ids]).astype(int),np.floor(y[ids]).astype(int)
            good=np.ones(len(ids),dtype=bool)
            for dx,dy in ((0,0),(1,0),(0,1),(1,1)):
                good &= np.isfinite(im.data[iy+dy,ix+dx])
            keep=np.zeros(len(sky),dtype=bool)
            keep[ids[good]]=True
            keep &= support[region]
            eligible=[(i,j) for i in range(4) for j in range(4)
                      if int((keep&(gx//5==i)&(gy//5==j)).sum())>=8]
            return info,dict(inside=int(len(ids)),count=int(keep.sum()),tiles=eligible),raw

    with ThreadPoolExecutor(max_workers=4) as executor:
        data=list(executor.map(survey,requests))
    results={}
    for info,support,raw in data:
        if not replay:
            with (directory/info["file"]).open("xb") as file:
                file.write(raw)
        results.setdefault(info["epoch"],{})[info["label"]]=dict(asset=info,support=support)
    selection={}
    candidate=[]
    for epoch,regions in results.items():
        centre=set(regions["center"]["support"]["tiles"])
        hits={label:len(centre&set(regions[label]["support"]["tiles"]))
              for label in ("outer01","outer11")}
        selection[epoch]=hits
        if max(hits.values())>=8:
            candidate.append(epoch)
        print(epoch,[x["support"]["count"] for x in regions.values()],hits)

    response=dict(schema="BKL046_M20_PS1_REMAINING_JOINT_SCIENCE_COVERAGE_V1",
                  candidates=candidate,geometricCommonAfterDECam=selection,excludedAlreadyExplored=sorted(explored),DECamPointSha256=baseline_sha,
                  listings=draft["listings"] if replay else [info for info,_,_ in listings.values()],results=results,
                  maskOrGaiaApplied=False,pixInsightStarted=False,scientificClosures=0)
    with (directory/("copertura-riprodotta.json" if replay else "copertura-rimanente.json")).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(response,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

