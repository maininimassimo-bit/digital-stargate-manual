from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
from itertools import product
import json
from pathlib import Path
import runpy
import sys
import warnings


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
HELPER=BASE/"BKL046-F656N-coppie-inedite-censimento-20261204"/"chip1.py"
HELPER_SHA="67ff78b2fe8dbe7040df423082e2922c2aac320b4d5da31d7bf0da858ba616ce"
FIRST_SHA="90d5ff569df7b8ccca445d498d641a3745080555c189d495e139c820ce22eae1"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    need(digest(raw)==pin,f"OMEGA_SECOND_CHIP_PIN:{path.name}")
    return raw


def main():
    report=Path(sys.argv[1])
    allow_fetch=len(sys.argv)==3 and sys.argv[2]=="fetch"
    source=json.loads(read(HERE/"riscontro.json",FIRST_SHA))
    read(HELPER,HELPER_SHA)
    helper=runpy.run_path(str(HELPER))
    sys.path[:0]=[str(helper["ASTRO"]),str(helper["SCIPY"])]
    import numpy as np
    from astropy.io.fits import Header
    from astropy.wcs import FITSFixedWarning,WCS

    args=sys.argv
    try:
        sys.argv=[args[0],str(BASE),str(helper["ASTRO"])]
        load=helper["module"]
        geo=load("BKL046-F656N-geometria-trasferimento-v711/geometria.py",helper["GEO"])
        selector=load("BKL046-F656N-NGC6440-intervalli-profilo-v710/verifica.py",helper["SELECTOR"])
        split=load("BKL046-F656N-30Dor-profilo-stellare-v707/profili.py",helper["PROFILES"])["split"]
    finally:
        sys.argv=args

    request=helper["request"]
    request.__globals__["HERE"]=HERE
    subset=HERE/"chip1-headers"
    subset.mkdir(exist_ok=True)

    def visit(entry):
        key,row=entry
        raw=read(HERE/f"{key}-flc.header",row["sha256"])
        second=geo["header"](HERE,key,row["program"])
        need(row["shape"][0]==4096,"OMEGA_FULL_FRAME")
        with io.BytesIO(raw) as stream:
            primary,_=helper["header"](stream,Header)
            sci,end=helper["header"](stream,Header)
        need(primary["NAXIS"]==0 and sci["CCDCHIP"]==2,"OMEGA_CHIP_TWO")
        start=end+helper["data_size"](sci)
        receipts=[]
        for ext,version in (("ERR",1),("DQ",1),("SCI",2)):
            if not allow_fetch:
                need((subset/f"{key}-{start}.prefix").is_file(),"OMEGA_CHIP_ONE_NOT_CACHED")
            body=request(row,key,start)
            with io.BytesIO(body) as stream:
                h,length=helper["header"](stream,Header)
            need((h["EXTNAME"],h["EXTVER"])==(ext,version),"OMEGA_EXTENSION")
            receipts.append(dict(offset=start,length=len(body),sha256=digest(body)))
            start+=length+helper["data_size"](h)
        need(h["CCDCHIP"]==1 and h["NAXIS1"]==4096,"OMEGA_CHIP_ONE")
        shape=(h["NAXIS1"],h["NAXIS2"])
        for field in list(h):
            if field.startswith(("D2IM","CPDIS","DP1","DP2")):
                del h[field]
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=FITSFixedWarning)
            wcs=WCS(h,naxis=2)
        need(wcs.has_celestial,"OMEGA_CHIP_ONE_WCS")
        return key,{1:(wcs,shape,row),2:second},receipts

    with ThreadPoolExecutor(max_workers=4 if allow_fetch else 1) as pool:
        readback=list(pool.map(visit,sorted(source["verifiedExposures"].items())))
    frames={key:value for key,value,_ in readback}
    ranges={key:receipt for key,_,receipt in readback}
    need(len(frames)==9 and source["gaiaCandidatesSharedWith30Dor"]==0,"OMEGA_CHIP_COHORT")
    _,stars,_=selector["catalogue"](BASE/"BKL046-F656N-coppie-inedite-censimento-20261204"/"ibbz01wlq-gaia.json",source["gaiaSha256"])
    projected={key:{chip:geo["project"](stars,frame) for chip,frame in visit.items()}
               for key,visit in frames.items()}
    for key,visit in projected.items():
        need(not np.any(visit[1][1]&visit[2][1]),f"OMEGA_CHIP_DUPLICATE:{key}")

    output=[]
    for group in source["pairs"]:
        for pair in group["comparisons"]:
            x,y=pair["exposures"]
            by_transfer={}
            for left,right in product((1,2),repeat=2):
                xy,inside=projected[y][right]
                common=projected[x][left][1]&inside
                counts=Counter(split(p) for p in xy[common])
                by_transfer[f"{left}->{right}"]=[counts[i] for i in range(3)]
            need(by_transfer["2->2"]==pair["counts"],"OMEGA_CHIP_TWO_REPLAY")
            same=[a+b for a,b in zip(by_transfer["1->1"],by_transfer["2->2"],strict=True)]
            pooled=[sum(c[i] for c in by_transfer.values()) for i in range(3)]
            output.append(dict(pair=[x,y],byTransfer=by_transfer,sameChipUnion=same,allTransfersUnion=pooled,
                               sameChipMinimum=min(same),allTransfersMinimum=min(pooled)))
    need(len(output)==25,"OMEGA_PAIRED_SCOPE")
    output.sort(key=lambda r:(-r["allTransfersMinimum"],-sum(r["allTransfersUnion"]),r["pair"]))
    result=dict(schema="BKL046_OMEGA_F656N_TR14_TWO_CHIP_COVERAGE_V1",chipTwoReportSha256=FIRST_SHA,
                headerRangeHelperSha256=HELPER_SHA,ranges=ranges,pairs=output,minimumRequiredPerGroup=20,
                sameChipPairsAtThreshold=sum(r["sameChipMinimum"]>=20 for r in output),
                allTransfersPairsAtThreshold=sum(r["allTransfersMinimum"]>=20 for r in output),
                crossChipCalibrationQualified=False,scientificPixelsRead=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps({"highestRank":output[0],"sameChipPairsAtThreshold":result["sameChipPairsAtThreshold"],
                      "allTransfersPairsAtThreshold":result["allTransfersPairsAtThreshold"]}))


if __name__=="__main__":
    main()