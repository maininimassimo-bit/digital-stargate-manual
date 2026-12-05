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
POSITIONS = {
    "center": (83.94765024759708,-5.192042308305871),
    "outer20": (83.77089494835737,-5.466024477348033),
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

    listings={k:listing(k,v) for k,v in POSITIONS.items()}
    center= listings["center"][1]
    outer= listings["outer20"][1]
    explored={"55573.28808","55910.41125","56273.46116","56285.36206","56319.2841"}
    remaining=sorted((set(center)&set(outer))-explored-{"stack"},key=float)
    requests=[(region,key,"sci",listings[region][1][key]["sci"]) for key in remaining for region in POSITIONS]

    def grid(region):
        outer=region=="outer20"
        size=63 if outer else 21
        x,y=[v.ravel() for v in np.meshgrid(np.arange(size),np.arange(size))]
        if outer:
            mask=(x//21==2)&(y//21==0)
            x,y=x[mask],y[mask]
        w=WCS(naxis=2)
        w.wcs.crval=(83.72164378886836,-5.416999259161917) if outer else POSITIONS["center"]
        w.wcs.cdelt=[1,1]
        w.wcs.crpix=[1,1]
        w.wcs.ctype=["RA---TAN","DEC--TAN"]
        sky=w.pixel_to_world((x-size//2)*(.6/257),(y-size//2)*(.6/257)).icrs
        return sky,x%21,y%21

    grids={region:grid(region) for region in POSITIONS}

    def survey(item):
        info,raw=asset(item)
        region,epoch,_,_=item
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
            eligible=[(i,j) for i in range(4) for j in range(4)
                      if int((keep&(gx//5==i)&(gy//5==j)).sum())>=8]
            return info,dict(inside=int(len(ids)),count=int(keep.sum()),tiles=eligible),raw

    with ThreadPoolExecutor(max_workers=4) as executor:
        data=list(executor.map(survey,requests))
    results={}
    for info,support,raw in data:
        with (directory/info["file"]).open("xb") as file:
            file.write(raw)
        results.setdefault(info["epoch"],{})[info["label"]]=dict(asset=info,support=support)
    candidate=[]
    for epoch,regions in results.items():
        a,b=(set(x["support"]["tiles"]) for x in regions.values())
        intersection=sorted(a&b)
        if len(intersection)>=8:
            candidate.append(epoch)
        print(epoch,[x["support"]["count"] for x in regions.values()],len(intersection))
    response=dict(schema="BKL046_ORION_PS1_REMAINING_SCIENCE_COVERAGE_V1",
                  candidates=candidate,excludedAlreadyExplored=sorted(explored),
                  listings=[info for info,_,_ in listings.values()],results=results,
                  maskOrGaiaApplied=False,pixInsightStarted=False,scientificClosures=0)
    with (directory/"copertura-rimanente.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(response,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

