"""Verify FLC metadata and coverage of the fixed independent GO-15594 cohort."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfileobj
import sys
from urllib.request import urlopen

base=Path(__file__).resolve().parent
geometry=run_path(r"O:\BKL046-NGC104-controlli-positivi-v1\verifica-geometria-flt.py")
fits,WCS=(geometry[key] for key in ("fits","WCS"))
roots={"idva07oqq":50,"ibla01eiq":40,"ibla02t1q":40,"idva07osq":697,"idva07owq":697}
s3="https://stpubdata.s3.amazonaws.com/hst/public/"
official="https://www.stsci.edu/hst-program-info/visits/?program="

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def exposure(root, verify):
    filename=f"{root}_flc.fits"
    url=s3+f"{root[:4]}/{root}/{filename}"
    program=15594 if root.startswith("idva") else 12339
    path=base/"flc"/filename
    new=not verify and not path.exists()
    temp=path.with_suffix(".partial") if new else path
    if new:
        with urlopen(url,timeout=45) as response,temp.open("xb") as dst:
            assert response.geturl()==url
            length=int(response.headers["Content-Length"])
            copyfileobj(response,dst,1024**2)
        assert temp.stat().st_size==length
    with fits.open(temp,memmap=False) as h:
        h.verify("exception")
        p=h[0].header
        assert p["ROOTNAME"].lower()==root and p["PROPOSID"]==program and p["EXPTIME"]==roots[root]
        assert p["DETECTOR"]=="UVIS" and p["FILTER"]=="F814W" and p["EXPFLAG"]=="NORMAL"
        assert p["PCTECORR"]=="COMPLETE" and not p["SUBARRAY"]
        frames={}
        for ext in (1,2):
            science=h["SCI",ext]
            assert science.header["BUNIT"].upper()=="ELECTRONS"
            assert all(h[name,ext].shape==science.shape for name in ("ERR","DQ"))
            chip=science.header["CCDCHIP"]
            w=WCS(science.header,fobj=h)
            assert w.has_distortion and w.has_celestial
            frames[chip]=(w,science.shape[1],science.shape[0])
        assert set(frames)=={1,2}
        attributes=("EXPTIME","CCDGAIN","CCDAMP","EXPSTART","RA_TARG","DEC_TARG","PA_V3","APERTURE",
                    "POSTARG1","POSTARG2","PCTETAB","MDRIZTAB","TARGNAME")
        row=dict(root=root,program=program,visit=root[4:6],source=url,leaf=filename,bytes=temp.stat().st_size,
                 metadata={key:p.get(key) for key in attributes},sha256=digest(temp))
    if new:
        temp.rename(path)
    return row,frames

def measure(src,target):
    table=geometry["sample"](src,target)
    total=sum(x["originPoints"] for x in table.values())
    usable=sum(x["originPoints"]-x["outside"] for x in table.values())
    return dict(usable=usable,total=total,fraction=usable/total,byChip=table)

def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    survey=base/"censimento-posizioni.json"
    import re
    candidates=json.loads(survey.read_bytes())["NGC5139"]["groups"]
    by_program={"15594":("07",),"12339":("01","02")}
    for root,seconds in roots.items():
        p="15594" if root.startswith("idva") else "12339"
        assert [root.upper(),seconds,("OMEGACEN" if p=="15594" else "OMEGA-CENTAURI")] in candidates[p]
    official_receipts={}
    for p,visits in by_program.items():
        page=base/f"visite-{p}.html"
        url=official+p
        if not verify and not page.exists():
            with urlopen(url,timeout=30) as response,page.open("xb") as dst:
                copyfileobj(response,dst)
        html=page.read_text(encoding="utf-8")
        for visit in visits:
            line,=re.findall(r'<tr\b[^>]*>\s*<td class="center-cell">'+visit+r'</td>(.*?)</tr>',html,re.S)
            assert ">Archived</a>" in line and "Failed" not in line,(p,visit)
        if p=="15594":
            rejected,=re.findall(r'<tr\b[^>]*>\s*<td class="center-cell">04</td>(.*?)</tr>',html,re.S)
            assert "Failed" in rejected and "Data Loss" in rejected
        official_receipts[p]=dict(url=url,sha256=digest(page),visits=visits)
    if not verify:
        (base/"flc").mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        data=list(pool.map(lambda root:exposure(root,verify),roots))
    pairs=[]
    for (first,w1),(second,w2) in combinations(data,2):
        directions=[measure(w1,w2),measure(w2,w1)]
        pairs.append(dict(roots=[first["root"],second["root"]],directions=directions,
                          minimum=min(d["fraction"] for d in directions)))
    content=dict(programs=[15594,12339],frames=[r for r,w in data],pairs=pairs,mastSurveySha256=digest(survey),
                 geometryDependencySha256=digest(Path(geometry["__file__"])),officialVisits=official_receipts,
                 minimumPairOverlap=min(p["minimum"] for p in pairs),
                 astrometryMeasured=False,photometryMeasured=False,scientificClosures=0)
    output=base/"riscontro-impronte-omega12339.json"
    raw=(json.dumps(content,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if verify:
        assert output.read_bytes()==raw
    else:
        with output.open("xb") as dst:
            dst.write(raw)
    print(json.dumps(dict(pairs=[(p["roots"],p["minimum"]) for p in pairs],
                         frames=[(r["root"],r["metadata"]) for r,w in data])))

if __name__=="__main__":
    main()

