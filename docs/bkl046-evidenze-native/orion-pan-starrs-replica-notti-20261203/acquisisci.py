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
    listings = {k:listing(k,v) for k,v in POSITIONS.items()}
    center = listings["center"][1]
    outer = listings["outer20"][1]
    shared = sorted(set(center)&set(outer)-{"stack"},key=float)
    selected = {}
    for epoch in shared:
        selected.setdefault(int(float(epoch)),epoch)
    selected = list(selected.values())[2:5]
    if len(selected)!=3:
        raise ValueError("Three additional distinct nights are required")
    requests = [(region,key,kind,row)
                for region,listing in listings.items() for key in selected
                if key in listing[1] for kind,row in listing[1][key].items()]
    with ThreadPoolExecutor(max_workers=4) as executor:
        data = list(executor.map(asset,requests))
    for label,(record,_,raw) in listings.items():
        name=f"{label}-listing.txt"
        with (directory/name).open("xb") as file:
            file.write(raw)
        record["file"]=name
    for record,raw in data:
        with (directory/record["file"]).open("xb") as file:
            file.write(raw)
    report=dict(schema="BKL046_ORION_PS1_PUBLIC_CUTOUTS_V1",cutoutPixels=SIZE, positions=POSITIONS,
                listings=[v[0] for v in listings.values()], selectedWarpMjd=selected,
                assets=[r for r,_ in data], scientificClosures=0,pixInsightStarted=False)
    with (directory/"acquisizione.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({"shared":selected,"assets":len(data),"bytes":sum(r["bytes"] for r,_ in data)}))


if __name__=="__main__":
    main()

