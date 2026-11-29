"""Measure the common detector footprints of the NGC2808 F814W references."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys
from urllib.request import urlopen

base=Path(__file__).resolve().parent
g=runpy.run_path(r"O:\BKL046-NGC104-controlli-positivi-v1\verifica-geometria-flt.py")
fits,WCS=g["fits"],g["WCS"]
shorts=("j9l947jfq","j9oy11k6q")
longs=("j9l947jgq","j9oy11k7q")


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:return file_digest(stream,"sha256").hexdigest()


def screen(meta,verify):
    hdr=meta["header"]
    root=hdr["ROOTNAME"].lower()
    full=base/"flc"/f"{root}_flc.fits"
    part=full.with_suffix(".partial")
    if not verify:
        with urlopen(meta["url"],timeout=20) as response,part.open("xb") as output:
            length=int(response.headers["Content-Length"])
            need(response.geturl()==meta["url"] and 100*1024**2<length<200*1024**2,root)
            size=0
            while buf:=response.read(1024**2):
                size+=len(buf)
                need(size<=length,root)
                output.write(buf)
        need(size==length and size%2880==0,root)
        path=part
    else:
        path=full
    with path.open("rb") as stream:
        need(sha256(stream.read(57600)).hexdigest()==meta["sha256"],root)
    with fits.open(path,memmap=False) as h:
        h.verify("exception")
        fit=h[0].header
        need(all(fit[k]==v for k,v in hdr.items()),root)
        frames={}
        for obj in (el for el in h if el.name=="SCI"):
            chip=obj.header["CCDCHIP"]
            need(chip not in frames and obj.shape==(2048,4096),root)
            frames[chip]=(WCS(obj.header,fobj=h),4096,2048)
        need(set(frames)=={1,2},root)
    if not verify:
        part.rename(full)
    return root,dict(sha256=sha(full),file=full.name,bytes=full.stat().st_size,url=meta["url"]),frames


def overlap(first,second):
    rows=g["sample"](first,second)
    n=sum(r["originPoints"] for r in rows.values())
    hit=sum(r["originPoints"]-r["outside"] for r in rows.values())
    return dict(covered=hit,points=n,fraction=hit/n)


def main():
    verify=sys.argv[1:]==["--verify"]
    need(verify or not sys.argv[1:],"Invalid options")
    inventory=base/"censimento-f814w-ngc2808.json"
    data=json.loads(inventory.read_bytes())
    rows={r["header"]["ROOTNAME"].lower():r for r in data["candidates"]}
    if not verify:
        (base/"flc").mkdir()
    with ThreadPoolExecutor(4) as workers:
        result=list(workers.map(lambda k:screen(rows[k],verify),(*shorts,*longs)))
    fields={r:h for r,_,h in result}
    tests=[shorts,*((a,b) for a in longs for b in shorts)]
    comparisons=[]
    for a,b in tests:
        forward=overlap(fields[a],fields[b])
        reverse=overlap(fields[b],fields[a])
        comparisons.append(dict(first=a,second=b,forward=forward,reverse=reverse,
                                minimumFraction=min(forward["fraction"],reverse["fraction"])))
    report=dict(inputInventorySha256=sha(inventory),files={r:m for r,m,_ in result},
                comparisons=comparisons,astrometricMatchesMeasured=False,
                photometryQualified=False,scientificClosures=0)
    doc=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    output=base/"riscontro-impronte-f814w.json"
    if verify:
        need(output.read_bytes()==doc,"Replay differs")
    else:
        with output.open("xb") as f:f.write(doc)
    print(json.dumps(comparisons))


if __name__=="__main__":
    main()
