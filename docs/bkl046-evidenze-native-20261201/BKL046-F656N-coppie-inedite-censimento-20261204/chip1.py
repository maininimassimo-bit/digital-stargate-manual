from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import urllib.request
import warnings

ROOT=Path("U:/coordinatore-r4-bkl046")
HERE=Path(__file__).parent
ASTRO=Path("O:/BKL046-ACS-WFC-runtime-7.2.0")
SCIPY=ROOT/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy"
TRIAL="1ecaabaa27dbee7c16ad6e91ea25a7c28db3fae2c01857027355b65da7c95ffd"
GEO="e71625077d68c11e5b01d69dbfa1ec88a83384da00a2352fa5358b9be80d5598"
SELECTOR="2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206"
PROFILES="5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659"
BLOCK=2880
RANGE=28800

def sha(raw):
    return sha256(raw).hexdigest()

def pinned(path,wanted):
    raw=path.read_bytes()
    if sha(raw)!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return raw

def module(relative,key):
    path=ROOT/relative
    code=pinned(path,key)
    scope=dict(__name__="frozen_helper",__file__=str(path))
    exec(compile(code,str(path),"exec"),scope)
    return scope

def request(row,key,offset):
    path=HERE/"chip1-headers"/f"{key}-{offset}.prefix"
    if path.exists():
        chunk=path.read_bytes()
    else:
        end=offset+RANGE-1
        if not 0<=offset<=end<row["size"]:
            raise ValueError("Header range outside object")
        url=row["url"]+f"?dsg-f656n-chip1={offset}-{end}"
        req=urllib.request.Request(url,headers={"Range":f"bytes={offset}-{end}","Accept-Encoding":"identity"})
        with urllib.request.urlopen(req,timeout=40) as response:
            if response.status!=206 or response.headers["Content-Range"]!=f"bytes {offset}-{end}/{row['size']}":
                raise ValueError("Range does not match product")
            chunk=response.read(RANGE+1)
        if len(chunk)!=RANGE:
            raise ValueError("Short header range")
        with path.open("xb") as file:
            file.write(chunk)
    if len(chunk)!=RANGE:
        raise ValueError("Cached header range length changed")
    return chunk

def header(stream,Header):
    start=stream.tell()
    h=Header.fromfile(stream)
    end=stream.tell()
    if end<=start or (end-start)%BLOCK:
        raise ValueError("Invalid FITS header size")
    return h,end

def data_size(h):
    if h["NAXIS"]!=2 or h.get("PCOUNT",0)!=0 or h.get("GCOUNT",1)!=1:
        raise ValueError("Unexpected FITS structure")
    size=h["NAXIS1"]*h["NAXIS2"]*abs(h["BITPIX"])//8
    return ((size+BLOCK-1)//BLOCK)*BLOCK

def main():
    report=Path(sys.argv[1])
    sys.path[:0]=[str(ASTRO),str(SCIPY)]
    from astropy.io.fits import Header
    from astropy.wcs import FITSFixedWarning,WCS
    saved=sys.argv
    try:
        sys.argv=[sys.argv[0],str(ROOT),str(ASTRO)]
        geo=module("BKL046-F656N-geometria-trasferimento-v711/geometria.py",GEO)
        selector=module("BKL046-F656N-NGC6440-intervalli-profilo-v710/verifica.py",SELECTOR)
        splitter=module("BKL046-F656N-30Dor-profilo-stellare-v707/profili.py",PROFILES)["split"]
    finally:
        sys.argv=saved
    main_report=json.loads(pinned(HERE/"misura.json",TRIAL))
    frames=main_report["exposures"]
    def full_long(key):
        row=frames[key]
        return row["exptime"]>=300 and row["shape"][0]==4096 and 2000<=row["shape"][1]<=2100
    pairs={tuple(p["datasets"]):[q for q in p["pairs"] if all(full_long(key) for key in q["exposures"])]
           for p in main_report["pointings"]}
    keys=sorted({key for rows in pairs.values() for row in rows for key in row["exposures"]})
    if len(keys)!=21 or sum(map(len,pairs.values()))!=29:
        raise ValueError("Different full-frame cohort")
    (HERE/"chip1-headers").mkdir(exist_ok=True)
    def read_chip(key):
        row=frames[key]
        raw=pinned(HERE/f"{key}-flc.header",row["sha256"])
        with io.BytesIO(raw) as stream:
            primary,_=header(stream,Header)
            sci,end=header(stream,Header)
        if primary["ROOTNAME"].lower()!=key or primary["NAXIS"]!=0 or sci["CCDCHIP"]!=2:
            raise ValueError("Primary and chip-two header mismatch")
        start=end+data_size(sci)
        receipts=[]
        for ext,version in (("ERR",1),("DQ",1),("SCI",2)):
            body=request(row,key,start)
            with io.BytesIO(body) as stream:
                h,n=header(stream,Header)
            if (h["EXTNAME"],h["EXTVER"])!=(ext,version):
                raise ValueError(f"Unexpected extension {key}")
            receipts.append(dict(offset=start,length=RANGE,rangeSha256=sha(body),headerSha256=sha(body[:n])))
            start+=n+data_size(h)
        if h["CCDCHIP"]!=1:
            raise ValueError("Unexpected second science chip")
        shape=[h["NAXIS1"],h["NAXIS2"]]
        for field in list(h):
            if field.startswith(("D2IM","CPDIS","DP1","DP2")):
                del h[field]
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=FITSFixedWarning)
            wcs=WCS(h,naxis=2)
        if not wcs.has_celestial:
            raise ValueError("Chip one has no celestial WCS")
        return key,(wcs,shape,row),receipts

    with ThreadPoolExecutor(max_workers=6) as pool:
        loaded=list(pool.map(read_chip,keys))
    second={key:value for key,value,_ in loaded}
    detail={}
    for group in main_report["pointings"]:
        datasets=tuple(group["datasets"])
        if not pairs[datasets]:
            continue
        cone=HERE/f"{datasets[0].lower()}-gaia.json"
        ids,stars,_=selector["catalogue"](cone,group["gaiaSha256"])
        needed={k for row in pairs[datasets] for k in row["exposures"]}
        projected={k:geo["project"](stars,second[k]) for k in needed}
        candidates=[]
        for old in pairs[datasets]:
            a,b=old["exposures"]
            coords,inside=projected[b]
            shared=inside & projected[a][1]
            counts=Counter(splitter(x) for x in coords[shared])
            tally=[counts[i] for i in range(3)]
            candidates.append(dict(exposures=[a,b],projected=int(shared.sum()),minimum=min(tally),groups=tally,
                                   chip2Minimum=old["minimum"],chip2Projected=old["projected"]))
        candidates.sort(key=lambda c:(-c["minimum"],-c["projected"],c["exposures"]))
        detail["/".join(datasets)]=candidates
    result=dict(schema="BKL046_F656N_CHIP_ONE_FEASIBILITY_V1",mainGeometrySha256=TRIAL,
                secondaryDetectorCalibrationQualified=False,examinedFullFrames=len(keys),
                comparedPairs=sum(map(len,pairs.values())),pointings=detail,
                recordedHeaderRanges={key:rows for key,_,rows in loaded},
                fullSciencePixelsRead=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
    print(json.dumps({key:rows[0] for key,rows in detail.items()}))

if __name__=="__main__":
    main()

