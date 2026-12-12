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
    out = directory/"candidati"
    out.mkdir()
    raw = (directory/"copertura-rimanente.json").read_bytes()
    report = json.loads(raw)
    listings = {k: listing(k,v) for k,v in POSITIONS.items()}
    for reference in report["listings"]:
        if listings[reference["label"]][0]["sha256"] != reference["sha256"]:
            raise ValueError("The live listing differs from the frozen science-footprint scan")
    items=[]
    science=[]
    for epoch in report["candidates"]:
        for label in POSITIONS:
            prior=report["results"][epoch][label]["asset"]
            row=listings[label][1][epoch]
            if prior["listed"]!=row["sci"]:
                raise ValueError("Unexpected science asset provenance")
            payload=(directory/prior["file"]).read_bytes()
            if sha256(payload).hexdigest()!=prior["sha256"]:
                raise ValueError("Fetched science differs")
            with (out/prior["file"]).open("xb") as f:
                f.write(payload)
            science.append(prior)
            items.extend((label,epoch,kind,row[kind]) for kind in ("mask","wt"))
    with ThreadPoolExecutor(max_workers=4) as executor:
        ancillary=list(executor.map(asset,items))
    for entry,data in ancillary:
        with (out/entry["file"]).open("xb") as f:
            f.write(data)
    result=dict(schema="BKL046_M20_PS1_PUBLIC_CUTOUTS_V1",cutoutPixels=SIZE,positions=POSITIONS,
                listings=report["listings"],selectedWarpMjd=report["candidates"],
                scienceFootprintSha256=sha256(raw).hexdigest(),
                assets=science+[entry for entry,_ in ancillary],scientificClosures=0,pixInsightStarted=False)
    with (out/"acquisizione.json").open("x", encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")
    print(len(result["assets"]))


if __name__=="__main__":
    main()

