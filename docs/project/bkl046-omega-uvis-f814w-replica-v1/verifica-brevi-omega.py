"""Screen public short UVIS exposures by official visit status and detector roll."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from runpy import run_path
import sys
from urllib.request import Request, urlopen

base=Path(__file__).resolve().parent
fits=run_path(str(base/"verifica-impronte-omega15594.py"))["fits"]
official="https://www.stsci.edu/hst-program-info/visits/?program="
s3="https://stpubdata.s3.amazonaws.com/hst/public/"

def cache(url,name,verify,header=False):
    path=base/name
    if path.exists():
        return path.read_bytes()
    assert not verify
    extra={"Range":"bytes=0-57599"} if header else {}
    with urlopen(Request(url,headers=extra),timeout=25) as r:
        assert r.geturl()==url
        raw=r.read(200001)
        assert 0<len(raw)<200001
        if header:
            assert r.status==206 and len(raw)==57600
    with path.open("xb") as f:
        f.write(raw)
    return raw

def metadata(args):
    prog,root,t,verify=args
    url=s3+f"{root[:4]}/{root}/{root}_flc.fits"
    data=cache(url,f"{root}.header",verify,True)
    h=fits.Header.fromfile(BytesIO(data))
    assert h["ROOTNAME"].lower()==root and h["PROPOSID"]==int(prog) and h["EXPTIME"]==t
    keys=("RA_TARG","DEC_TARG","PA_V3","EXPSTART","EXPTIME","DETECTOR","FILTER","CCDGAIN",
          "SUBARRAY","EXPFLAG","APERTURE","POSTARG1","POSTARG2","PCTECORR")
    return dict(program=int(prog),root=root,headerSha256=sha256(data).hexdigest(),url=url,
                meta={key:h.get(key) for key in keys},
                angularDistanceTo90DegSymmetry=abs((h["PA_V3"]-135.638306+45)%90-45))

def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    programs=json.loads((base/"censimento-posizioni.json").read_bytes())["NGC5139"]["groups"]
    checked=[]
    excluded=[]
    pages={}
    for program in ("11911","12339","15594"):
        url=official+program
        page=cache(url,f"visite-{program}.html",verify)
        pages[program]=dict(url=url,sha256=sha256(page).hexdigest())
        for name,t,target in programs[program]:
            root=name.lower()
            if not 25<=t<=60 or not root.endswith("q"):
                continue
            visit=root[4:6]
            line,=re.findall(r'<tr\b[^>]*>\s*<td class="center-cell">'+visit+r'</td>(.*?)</tr>',page.decode(),re.S)
            if ">Archived</a>" in line and "Failed" not in line:
                checked.append((program,root,t,verify))
            else:
                excluded.append(dict(program=int(program),root=root,visit=visit))
    with ThreadPoolExecutor(6) as pool:
        items=list(pool.map(metadata,checked))
    eligible=[r for r in items if r["meta"]["EXPFLAG"]=="NORMAL" and r["meta"]["DETECTOR"]=="UVIS"
              and r["meta"]["FILTER"]=="F814W" and r["meta"]["PCTECORR"]=="COMPLETE"
              and not r["meta"]["SUBARRAY"] and r["meta"]["CCDGAIN"]==1.5]
    result=dict(pages=pages,excludedVisitStatus=excluded,headers=items,eligible=eligible,
                geometryMeasured=False,photometryMeasured=False,scientificClosures=0)
    data=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    path=base/"riscontro-brevi-omega.json"
    if verify:
        assert path.read_bytes()==data
    else:
        with path.open("xb") as f:
            f.write(data)
    print(json.dumps([[r["root"],r["meta"]["EXPTIME"],r["meta"]["PA_V3"],
        r["angularDistanceTo90DegSymmetry"],r["meta"]["RA_TARG"],r["meta"]["DEC_TARG"]] 
        for r in sorted(eligible,key=lambda r:r["angularDistanceTo90DegSymmetry"])]))

if __name__=="__main__":
    main()

