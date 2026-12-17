"""Measure overlap between the F502N-only visit 04 and suitable visit 06 frames."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
from urllib.request import urlopen

base=Path(__file__).resolve().parent
earlier=Path(r"O:\BKL046-ACS17979-visite-riuscite-v1")
common=runpy.run_path(str(earlier/"acquisisci-f502n.py"))
fits,source=common["fits"],common["source"]
WCS=common["WCS"]
references=("jfln06uyq","jfln06v0q","jfln06v8q","jfln06vaq","jfln06upq","jfln06urq")


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:return file_digest(stream,"sha256").hexdigest()


def geometry(path,root,seconds):
    out={}
    with fits.open(path,memmap=False) as h:
        h.verify("exception")
        header=h[0].header
        need(header["PROPOSID"]==17979 and header["ROOTNAME"].lower()==root and
             header["EXTEND"] and header["FILTER1"]=="F502N" and
             header["CCDGAIN"]==2 and header["EXPTIME"]==seconds,root)
        for obj in [d for d in h if d.name=="SCI"]:
            chip=obj.header["CCDCHIP"]
            need(chip not in out and obj.shape==(2048,4096),root)
            out[chip]=(WCS(obj.header,fobj=h),4096,2048)
    need(set(out)=={1,2},root)
    return out


def acquire(meta,verify):
    root=meta["header"]["ROOTNAME"].lower()
    path=base/"flc"/f"{root}_flc.fits"
    partial=path.with_suffix(".partial")
    if not verify and not path.exists():
        with urlopen(meta["url"],timeout=20) as response,partial.open("xb") as out:
            total=0
            size=int(response.headers["Content-Length"])
            need(100*1024**2<size<200*1024**2 and response.geturl()==meta["url"],root)
            while buf:=response.read(1024**2):
                total+=len(buf)
                need(total<=size,root)
                out.write(buf)
        need(total==size and size%2880==0,root)
        with partial.open("rb") as f:
            from hashlib import sha256
            need(sha256(f.read(57600)).hexdigest()==meta["headerSha256"],root)
        geometry(partial,root,30)
        partial.rename(path)
    with path.open("rb") as stream:
        from hashlib import sha256
        need(sha256(stream.read(57600)).hexdigest()==meta["headerSha256"],root)
    return root,geometry(path,root,30),dict(sha256=sha(path),bytes=path.stat().st_size,url=meta["url"])


def main():
    verify=sys.argv[1:]==["--verify"]
    need(verify or not sys.argv[1:],"Unexpected argument")
    census=base/"censimento-f502n-visite04.json"
    group,=[x for x in json.loads(census.read_bytes())["programs"] if x["program"]==17979]
    need(group["visit"]=="04" and len(group["exposures"])==4,"Inventory")
    if not verify:
        (base/"flc").mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        samples=list(pool.map(lambda row:acquire(row,verify),group["exposures"]))
    reference=earlier/"riscontro-flc-f502n.json"
    records=json.loads(reference.read_bytes())["files"]
    other={}
    for root in references:
        path=earlier/"flc-f502n"/f"{root}_flc.fits"
        need(sha(path)==records[root]["sha256"],root)
        other[root]=geometry(path,root,360 if root in references[:4] else 30)
    rows=[]
    for root,current,_ in samples:
        for target,image in other.items():
            forward=source["fraction"](current,image)
            reverse=source["fraction"](image,current)
            rows.append(dict(short04=root,frame06=target,forward=forward,reverse=reverse,
                             overlap=min(forward["fraction"],reverse["fraction"])))
    rows.sort(key=lambda r:(-r["overlap"],r["short04"],r["frame06"]))
    output=dict(censusSha256=sha(census),referenceSha256=sha(reference),
                files={r:d for r,_,d in samples},overlaps=rows,photometryMeasured=False,
                scientificClosures=0)
    data=(json.dumps(output,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    path=base/"riscontro-visita04-17979.json"
    if verify:
        need(path.read_bytes()==data,"Replay differs")
    else:
        with path.open("xb") as f:f.write(data)
    print(json.dumps([(r["short04"],r["frame06"],r["overlap"]) for r in rows]))


if __name__=="__main__":
    main()
