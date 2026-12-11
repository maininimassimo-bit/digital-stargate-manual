"""Verify two historical independent ACS F502N cohorts."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
from itertools import combinations
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfileobj
import sys
from urllib.request import urlopen

base=Path(__file__).resolve().parent
g=run_path(r"O:\BKL046-NGC104-controlli-positivi-v1\verifica-geometria-flt.py")
fits,WCS=g["fits"],g["WCS"]


def sha(p):
    with p.open("rb") as f:return file_digest(f,"sha256").hexdigest()


def collect(row,verify):
    root=row["root"]
    dest=base/"flc"/f"{root}_flc.fits"
    if verify or dest.exists():
        path=dest
    else:
        path=dest.with_suffix(".partial")
        with urlopen(row["url"],timeout=45) as req,path.open("xb") as out:
            assert req.geturl()==row["url"]
            expected=int(req.headers["Content-Length"])
            copyfileobj(req,out,1024**2)
        assert path.stat().st_size==expected
    with path.open("rb") as f:
        assert sha256(f.read(57600)).hexdigest()==row["headerSha256"]
    with fits.open(path,memmap=False) as h:
        h.verify("exception")
        primary=h[0].header
        assert primary["EXPTIME"]==row["metadata"]["EXPTIME"] and primary["EXPFLAG"]=="NORMAL"
        assert primary["DETECTOR"]=="WFC" and not primary["SUBARRAY"] and primary["CCDGAIN"]==2
        frames={}
        for ext in (1,2):
            sci=h["SCI",ext]
            chip=sci.header["CCDCHIP"]
            wcs=WCS(sci.header,fobj=h)
            assert wcs.has_distortion and wcs.has_celestial and chip not in frames
            assert all(h[x,ext].shape==sci.shape for x in ("ERR","DQ"))
            frames[chip]=(wcs,sci.shape[1],sci.shape[0])
        assert set(frames)=={1,2}
        meta=dict(root=root,program=row["program"],visit=row["visit"],seconds=primary["EXPTIME"],sha256=sha(path),bytes=path.stat().st_size,
                  leaf=dest.name,durationClass="short" if primary["EXPTIME"]<100 else "long",
                  chips={str(c):[width,height] for c,(_,width,height) in frames.items()},
                  units=[h["SCI",ext].header["BUNIT"] for ext in (1,2)])
    if path!=dest:
        path.rename(dest)
    return root,frames,meta


def coverage(a,b):
    one=g["sample"](a,b)
    total=sum(x["originPoints"] for x in one.values())
    found=sum(x["originPoints"]-x["outside"] for x in one.values())
    return [found,total]


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    inventory=base/"censimento-f502n-storico.json"
    src=json.loads(inventory.read_bytes())
    selected={
      "14398":("jd1y01ocq","jd1y01oeq","jd1y01p3q","jd1y01p5q"),
      "17656":("jfdp02vlq","jfdp02vnq","jfdp02vxq","jfdp02vzq"),
    }
    wanted={r for ss in selected.values() for r in ss}
    chosen=[r for r in src["normalF502n"] if r["root"] in wanted]
    assert len(chosen)==len(wanted)==8
    if not verify:
        (base/"flc").mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        rows=list(pool.map(lambda r:collect(r,verify),chosen))
    finals=[]
    for (a,wa,_),(b,wb,_) in combinations(rows,2):
        if a[:4]!=b[:4]:
            continue
        directions=[coverage(wa,wb),coverage(wb,wa)]
        finals.append(dict(roots=[a,b],directions=directions,minimum=min(x/y for x,y in directions)))
    report=dict(censusSha256=sha(inventory),selected=selected,files=[m for _,_,m in rows],overlaps=finals,
                astrometryMeasured=False,photometryMeasured=False,scientificClosures=0)
    data=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-impronte-f502n-storico.json"
    if verify:
        assert out.read_bytes()==data
    else:
        with out.open("xb") as f:f.write(data)
    print(json.dumps(finals))

if __name__=="__main__":
    main()
