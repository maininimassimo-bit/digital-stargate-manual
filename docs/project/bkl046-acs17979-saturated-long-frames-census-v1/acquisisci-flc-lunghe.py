"""Retrieve and screen long frames from the completed GO17979 visit 06."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys
from urllib.request import urlopen

base=Path(__file__).resolve().parent
source=runpy.run_path(str(base/"acquisisci-flc.py"))
np=source["geom"]["np"]
fits,WCS=source["fits"],source["WCS"]
directory=base/"flc-lunghe"
shorts=("jfln06uxq","jfln06v3q")


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def inspect(path,root):
    with fits.open(path,memmap=False) as h:
        h.verify("exception")
        p=h[0].header
        need(p["ROOTNAME"].lower()==root and p["PROPOSID"]==17979 and p["EXPTIME"]==150 and
             p["DETECTOR"]=="WFC" and p["FILTER1"]=="F606W" and p["EXPFLAG"]=="NORMAL" and
             p["CCDGAIN"]==2 and not p["SUBARRAY"],root)
        detectors,counts={},{}
        for sci in (d for d in h if d.name=="SCI"):
            chip=sci.header["CCDCHIP"]
            need(chip not in detectors and sci.shape==(2048,4096),root)
            detectors[chip]=(WCS(sci.header,fobj=h),4096,2048)
            q=np.asarray(h["DQ",sci.ver].data,dtype=np.uint16)
            full=(q&256)!=0
            counts[str(chip)]=dict(fullWellPixels=int(full.sum()),
                 fullWellWithAdcClip=int(np.count_nonzero(full&((q&2048)!=0))),
                 fullWellWithDrizzle4096=int(np.count_nonzero(full&((q&4096)!=0))))
    need(set(detectors)=={1,2},root)
    return detectors,counts


def fetch(item):
    root,verify=item
    name=f"{root}_flc.fits"
    path=directory/name
    partial=path.with_suffix(".partial")
    url=f"https://stpubdata.s3.amazonaws.com/hst/public/jfln/{root}/{name}"
    if not verify:
        total=0
        digest=sha256()
        with urlopen(url,timeout=20) as response,partial.open("xb") as stream:
            length=int(response.headers["Content-Length"])
            need(response.geturl()==url and 100*1024**2<length<200*1024**2,url)
            while chunk:=response.read(1024**2):
                total+=len(chunk)
                need(total<=length,root)
                digest.update(chunk)
                stream.write(chunk)
        need(total==length and total%2880==0 and digest.hexdigest()==sha(partial),root)
        geometry,counts=inspect(partial,root)
        partial.rename(path)
    else:
        geometry,counts=inspect(path,root)
    return root,geometry,dict(url=url,bytes=path.stat().st_size,sha256=sha(path),dq=counts)


def main():
    verify=sys.argv[1:]==["--verify"]
    need(verify or not sys.argv[1:],"Invalid arguments")
    census=base/"censimento-17979.json"
    tables=json.loads(census.read_bytes())["observations"]["06"]
    targets=[r["values"]["ROOTNAME"].lower() for r in tables if all(
        r["values"][key]==value for key,value in (("EXPTIME",150),("FILTER1","F606W"),
                                                 ("CCDGAIN",2),("EXPFLAG","NORMAL")))]
    need(len(targets)==6 and len(set(targets))==6,targets)
    if not verify:
        directory.mkdir()
    with ThreadPoolExecutor(max_workers=4 if not verify else 2) as pool:
        observations=list(pool.map(fetch,[(r,verify) for r in targets]))
    brief=base/"riscontro-flc-17979.json"
    catalogue=json.loads(brief.read_bytes())["files"]
    control={}
    for r in shorts:
        record,control[r]=source["projected_geometry"](base/"flc"/f"{r}_flc.fits",r,17979)
        need(record["sha256"]==catalogue[r]["sha256"],r)
    paired=[]
    for root,geo,_ in observations:
        for name,older in control.items():
            a,b=source["fraction"](geo,older),source["fraction"](older,geo)
            paired.append(dict(long=root,short=name,forward=a,reverse=b,
                               minimumFraction=min(a["fraction"],b["fraction"])))
    paired.sort(key=lambda x:(-x["minimumFraction"],x["long"],x["short"]))
    result=dict(censusSha256=sha(census),shortReportSha256=sha(brief),
                files={r:f for r,_,f in observations},overlaps=paired,
                saturatedSourcesIdentified=False,photometryMeasured=False,scientificClosures=0)
    content=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    out=base/"riscontro-flc-lunghe-17979.json"
    if verify:
        need(out.read_bytes()==content,"Read-back differs")
    else:
        with out.open("xb") as stream:
            stream.write(content)
    print(json.dumps(dict(pairs=[(x["long"],x["short"],x["minimumFraction"]) for x in paired],
                          flags={r:f["dq"] for r,_,f in observations})))


if __name__=="__main__":
    main()
