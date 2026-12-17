"""Screen science overlap for normal 40 s NGC104 observations in GO14949 and GO17656."""
from hashlib import file_digest
from html import unescape
import json
from pathlib import Path
import re
import runpy
import sys
from urllib.request import urlopen

base = Path(__file__).resolve().parent
geom = runpy.run_path(str(base / "verifica-geometria-flt.py"))
fits = geom["fits"]
WCS = geom["WCS"]
plans = {
    14949: [
        (r"O:\BKL046-GO14949-nuovo-puntamento-v1", "jdg302ctq", "flc"),
        (r"O:\BKL046-GO14949-nuovo-puntamento-v1", "jdg302cvq", "flc"),
        (r"O:\BKL046-GO14949-terzo-puntamento-v1", "jdg302cxq", "flc"),
        (r"O:\BKL046-GO14949-terzo-puntamento-v1", "jdg302czq", "flc"),
    ],
    17656: [
        (r"O:\BKL046-ACS17656-01-scorta-gain2-v1", "jfdp02vwq", "flt"),
        (r"O:\BKL046-ACS17656-01-scorta-gain2-v1", "jfdp02w3q", "flt"),
    ],
}
minimum_overlap = .60


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def report_origin(program, read_only):
    url=f"https://www.stsci.edu/hst-program-info/visits/?program={program}"
    path=base/f"visits-{program}.html"
    if not read_only and not path.exists():
        with urlopen(url,timeout=15) as response:
            data=response.read(512*1024+1)
            check(response.geturl()==url and 0<len(data)<=512*1024,program)
        with path.open("xb") as stream:
            stream.write(data)
    data=path.read_text(encoding="utf-8")
    pattern=r'<tr\b[^>]*>\s*<td class="center-cell">02</td>(.*?)</tr>'
    row,=re.findall(pattern,data,flags=re.S)
    cells=[ " ".join(unescape(re.sub(r"<[^>]+>"," ",inner)).split())
            for inner in re.findall(r"<td\b[^>]*>(.*?)</td>",row,flags=re.S) ]
    check(len(cells) in (6,7) and cells[0]=="Archived" and cells[1]=="NGC104" and not any(cells[6:]),cells)
    return dict(program=program,visit="02",status="Archived",problemReport=False,
                source=url,sha256=digest(path))


def retrieve(program, spec):
    directory, root, kind=spec
    path=Path(directory)/f"{root}_{kind}.fits"
    with fits.open(path,memmap=False) as h:
        hd=h[0].header
        check(hd["PROPOSID"]==program and hd["ROOTNAME"].lower()==root and root[4:6]=="02" and
              hd["EXPTIME"]==40 and hd["FILTER1"]=="F606W" and hd["EXPFLAG"]=="NORMAL" and
              hd["CCDGAIN"]==2 and hd["DETECTOR"]=="WFC" and hd["TARGNAME"]=="NGC104",root)
        images={}
        for sx in (1,2):
            s=h["SCI",sx]
            check(s.shape==(2048,4096),root)
            images[s.header["CCDCHIP"]]=(WCS(s.header,fobj=h),4096,2048)
    check(set(images)=={1,2},root)
    return dict(root=root,program=program,visit="02",utcMjd=float(hd["EXPSTART"]),
                fits=path.name,sha256=digest(path)), images


def overlap(source,target):
    direction=geom["sample"](source,target)
    n=sum(x["originPoints"] for x in direction.values())
    hit=sum(x["originPoints"]-x["outside"] for x in direction.values())
    return dict(points=n,matched=hit,fraction=hit/n)


def main():
    verify=sys.argv[1:]==["--verify"]
    check(verify or not sys.argv[1:],"Invalid argument")
    origin={prog:report_origin(prog,verify) for prog in plans}
    distinct={prog:[retrieve(prog,spec) for spec in cases] for prog,cases in plans.items()}
    pairs=[]
    for left,a in distinct[14949]:
        for right,b in distinct[17656]:
            forward,back=overlap(a,b),overlap(b,a)
            rank=min(forward["fraction"],back["fraction"])
            pairs.append(dict(roots=[left["root"],right["root"]],leftToRight=forward,rightToLeft=back,
                              eligibleForAstrometricTest=rank>=minimum_overlap,rank=rank))
    pairs.sort(key=lambda x:(-x["rank"],x["roots"]))
    report=dict(visitStatus=origin,inputs={prog:[x for x,_ in rows] for prog,rows in distinct.items()},
                pairs=pairs,minimumOverlap=minimum_overlap,photometryMeasured=False,
                scientificClosures=0)
    p=base/"riscontro-controlli-positivi.json"
    data=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if verify:
        check(p.read_bytes()==data,"Replay differs")
    else:
        with p.open("xb") as stream:
            stream.write(data)
    print(json.dumps(pairs))


if __name__=="__main__":
    main()
