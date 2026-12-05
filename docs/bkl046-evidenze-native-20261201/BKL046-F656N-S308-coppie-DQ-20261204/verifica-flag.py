from ast import FunctionDef, parse
from collections import Counter
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).parent
ROOT=HERE.parent
OLD=ROOT/"BKL046-F656N-coppie-inedite-censimento-20261204"
ASTRO=Path("O:/BKL046-ACS-WFC-runtime-7.2.0")
SCIPY=ROOT/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy"
GEOM="1ecaabaa27dbee7c16ad6e91ea25a7c28db3fae2c01857027355b65da7c95ffd"
PLAN="fab48786eeeac9fda87cfa6e1f79a6bb102675e3734ac2fd4ff0be6dd1dd258d"
REPRO="dffd9a6ebd45ab889836a2f64b5b561e84f31e652b51aa8a44ae797c3419d795"
DQ="869507c34581557505b879c4c3cd052c7402a18d9ec0916876e89f1e49b06e4e"


def need(ok,message):
    if not ok:
        raise ValueError(message)


def checked(path,pin):
    with path.open("rb") as file:
        need(file_digest(file,"sha256").hexdigest()==pin,"PIN:"+path.name)
    return path


def code(relative,pin):
    return runpy.run_path(str(checked(ROOT/relative,pin)))


def tally(mask,groups,np):
    hit=Counter(groups[i] for i in np.flatnonzero(mask))
    return [hit[n] for n in range(3)]


def labels(values,xy,inside,radius,np):
    out=np.zeros(len(xy),dtype=np.int32)
    yy,xx=np.mgrid[-7:8,-7:8]
    for i in np.flatnonzero(inside):
        x,y=xy[i]
        cx,cy=round(x),round(y)
        patch=values[cy-7:cy+8,cx-7:cx+8]
        keep=(xx+cx-x)**2+(yy+cy-y)**2<=radius**2
        out[i]=np.bitwise_or.reduce(patch[keep])
    return out


def flag_table(data,a,b):
    common=0
    exact=Counter()
    bits=Counter()
    for chip in (1,2):
        _,first_inside,_,first_flags=data[a][chip]
        _,second_inside,_,second_flags=data[b][chip]
        for x,y in zip(first_flags[first_inside&second_inside],second_flags[first_inside&second_inside],strict=True):
            common+=1
            q=int(x)|int(y)
            exact[q]+=1
            for j in range(16):
                if q&(1<<j):
                    bits[1<<j]+=1
    return dict(common=common,intact=exact[0],sole4096=exact[4096],
                mixed4096=sum(v for k,v in exact.items() if k!=4096 and k&4096),
                without4096=sum(v for k,v in exact.items() if k and not k&4096),
                overlappingBitCounts=dict(sorted(bits.items())))


def pair(data,a,b,ids,ring,split,np):
    result={}
    pooled={key:np.zeros(len(ids),dtype=bool) for key in ("projected",*ring)}
    groups={}
    for chip in (1,2):
        _,first_inside,first_dq,_=data[a][chip]
        bx,second_inside,second_dq,_=data[b][chip]
        geometric=first_inside&second_inside
        for i in np.flatnonzero(geometric):
            need(i not in groups,"SOURCE_DUPLICATED_ACROSS_CHIPS")
            groups[i]=split(bx[i])
        support={"projected":geometric,**{r:geometric & first_dq[r] & second_dq[r] for r in ring}}
        counts={}
        for key,mask in support.items():
            pooled[key]|=mask
            counts[str(key)]=tally(mask,groups,np)
        result[str(chip)]=counts
    sums={}
    for key,mask in pooled.items():
        counts=tally(mask,groups,np)
        sums[str(key)]=dict(groups=counts,minimum=min(counts),stars=int(mask.sum()))
    return dict(pair=[a,b],countsByChip=result,pooledCountsDiagnostic=sums)


def main():
    report=Path(sys.argv[1])
    ingress_pin=sys.argv[2]
    sys.path[:0]=[str(ASTRO),str(SCIPY)]
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning

    plan=json.loads(checked(HERE/"protocollo.json",PLAN).read_bytes())
    inputs=json.loads(checked(HERE/"ingressi.json",ingress_pin).read_bytes())
    previous=json.loads(checked(OLD/"misura.json",GEOM).read_bytes())
    old_control=json.loads(checked(OLD/"riscontro-DQ-S308.json",REPRO).read_bytes())
    need(inputs["protocolSha256"]==PLAN and [r["root"] for r in inputs["files"]]==plan["exposures"],
         "FROZEN_COHORT")
    ring=tuple(plan["supportRadiiPixel"])
    group=next(x for x in previous["pointings"] if "/".join(x["datasets"])==plan["cohort"])
    saved=sys.argv
    try:
        sys.argv=[sys.argv[0],str(ROOT),str(ASTRO)]
        geo=code("BKL046-F656N-geometria-trasferimento-v711/geometria.py","e71625077d68c11e5b01d69dbfa1ec88a83384da00a2352fa5358b9be80d5598")
        selector=code("BKL046-F656N-NGC6440-intervalli-profilo-v710/verifica.py","2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206")
        split=code("BKL046-F656N-30Dor-profilo-stellare-v707/profili.py","5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659")["split"]
    finally:
        sys.argv=saved
    ids,stars,_=selector["catalogue"](OLD/"ic2b010c0-gaia.json",group["gaiaSha256"])
    old=(ROOT/"BKL046-F656N-verifica-visite-30Dor-v702/gaia-mast-response.json").read_bytes()
    need(sha256(old).hexdigest()==previous["calibrationGaiaSha256"],"CALIBRATION_CATALOGUE")
    need(not(set(ids)&{str(r["source_id"]) for r in json.loads(old)["data"]}),"CALIBRATION_OVERLAP")
    prior_code=checked(ROOT/"BKL046-F656N-NGC6440-DQ-selezione-20261204"/"seleziona.py",DQ).read_text(encoding="utf-8")
    node=next(f for f in parse(prior_code).body if isinstance(f,FunctionDef) and f.name=="mask_support")
    yy,xx=np.mgrid[-7:8,-7:8]
    isolated=dict(np=np,xx=xx,yy=yy,RING=ring,require=need)
    exec(compile("".join(prior_code.splitlines(keepends=True)[node.lineno-1:node.end_lineno]),"<pinned DQ selector>","exec"),isolated)
    mask_support=isolated["mask_support"]
    data={}
    for spec in inputs["files"]:
        root=spec["root"]
        name=root+"-flc.fits"
        target=(OLD if spec["reusedHistoricalInput"] else HERE)/name
        need(spec["file"]==name and previous["exposures"][root]["sha256"]==spec["headerSha256"],"INPUT_SCOPE")
        path=checked(target,spec["sha256"])
        need(path.stat().st_size==spec["bytes"],"INPUT_SIZE")
        data[root]={}
        with fits.open(path,memmap=True,do_not_scale_image_data=True) as hd,warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=FITSFixedWarning)
            for version in (1,2):
                sci=hd["SCI",version]
                dq=hd["DQ",version]
                chip=sci.header["CCDCHIP"]
                need(dq.shape==sci.shape and chip in (1,2) and sci.shape[1]==4096 and dq.header["BITPIX"]==16 and
                     dq.header.get("BSCALE",1)==1 and dq.header.get("BZERO",0) in (0,32768),"DQ_SHAPE_OR_SCALE")
                dims=tuple(reversed(sci.shape))
                wcs=WCS(sci.header,hd).celestial
                xy,inside=geo["project"](stars,(wcs,dims,{"mjd":hd[0].header["EXPSTART"]}))
                values=np.asarray(dq.data,dtype=np.int32)+dq.header.get("BZERO",0)
                masks=mask_support(values,xy,inside)
                flags=labels(values,xy,inside,3.,np)
                np.testing.assert_array_equal((flags==0)&inside,masks[3.])
                data[root][chip]=(xy,inside,masks,flags)
        need(set(data[root])=={1,2},"TWO_CHIP_SCOPE")
    rows=[pair(data,a,b,ids,ring,split,np) for a,b in plan["pairs"]]
    replicated=next(p for p in rows if p["pair"]==old_control["pair"])
    need(replicated["countsByChip"]==old_control["countsByChip"] and
         replicated["pooledCountsDiagnostic"]==old_control["pooledCountsDiagnostic"],"ORIGINAL_PAIR_DID_NOT_REPLAY")
    summary={}
    for r in ("projected",*ring):
        k=str(r)
        ranking=sorted(rows,key=lambda row:(-row["pooledCountsDiagnostic"][k]["minimum"],
                                             -row["pooledCountsDiagnostic"][k]["stars"],row["pair"]))
        best=ranking[0]
        summary[k]=dict(bestPair=best["pair"],**best["pooledCountsDiagnostic"][k],
                        pairsAtThreshold=sum(row["pooledCountsDiagnostic"][k]["minimum"]>=plan["minimumPerGroup"] for row in rows))
    categories=[]
    for row in rows:
        a,b=row["pair"]
        flag=flag_table(data,a,b)
        need(flag["intact"]==row["pooledCountsDiagnostic"]["3"]["stars"],"FLAG_TALLY_MISMATCH")
        categories.append(dict(pair=[a,b],**flag))
    outcome=dict(schema="BKL046_F656N_S308_ALL_PUBLIC_PAIR_DQ_RESULT_V1",planSha256=PLAN,inputsSha256=ingress_pin,
                 exposures=len(data),pairs=len(rows),originalS308PairReplayed=True,summary=summary,rows=rows,
                 pooledChipCountsDiagnosticOnly=True,calibrationTransferQualified=False,
                 flagAttritionAtThreePixels=categories,guideOrPhotometryEvaluated=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(outcome,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
    print(json.dumps(summary,separators=(",",":")))

if __name__=="__main__":
    main()

