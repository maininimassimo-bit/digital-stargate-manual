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
ASTRO=Path("O:/BKL046-ACS-WFC-runtime-7.2.0")
SCIPY=ROOT/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy"
GEOM="1ecaabaa27dbee7c16ad6e91ea25a7c28db3fae2c01857027355b65da7c95ffd"
PLAN="c093315b965d67ac4d73b0f9d1edb4aa7c165bbea16b3772d497403e389f6d4b"
INGRESS="97a0584af3db6ac40d7c47e05fb5290719a3bcad04d90b0c16a9b2fd4b8b3991"
DQ="869507c34581557505b879c4c3cd052c7402a18d9ec0916876e89f1e49b06e4e"


def checked(path,pin):
    with path.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=pin:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def scope(relative,pin):
    return runpy.run_path(str(checked(ROOT/relative,pin)))


def main():
    report=Path(sys.argv[1])
    sys.path[:0]=[str(ASTRO),str(SCIPY)]
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    signed_plan=json.loads(checked(HERE/"protocollo-S308-DQ.json",PLAN).read_bytes())
    inputs=json.loads(checked(HERE/"ingressi-S308.json",INGRESS).read_bytes())
    previous=json.loads(checked(HERE/"misura.json",GEOM).read_bytes())
    if tuple(x["root"] for x in inputs["files"])!=tuple(signed_plan["pair"]):
        raise ValueError("Wrong pairing")
    group=next(x for x in previous["pointings"] if x["datasets"]==["IC2B010C0","IC2B020A0"])
    ring=tuple(signed_plan["supportRadiiPixel"])
    saved=sys.argv
    try:
        sys.argv=[sys.argv[0],str(ROOT),str(ASTRO)]
        geo=scope("BKL046-F656N-geometria-trasferimento-v711/geometria.py","e71625077d68c11e5b01d69dbfa1ec88a83384da00a2352fa5358b9be80d5598")
        selector=scope("BKL046-F656N-NGC6440-intervalli-profilo-v710/verifica.py","2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206")
        split=scope("BKL046-F656N-30Dor-profilo-stellare-v707/profili.py","5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659")["split"]
    finally:
        sys.argv=saved
    ids,stars,_=selector["catalogue"](HERE/"ic2b010c0-gaia.json",group["gaiaSha256"])
    old=(ROOT/"BKL046-F656N-verifica-visite-30Dor-v702/gaia-mast-response.json").read_bytes()
    if sha256(old).hexdigest()!=previous["calibrationGaiaSha256"]:
        raise ValueError("Calibration field changed")
    if set(ids)&{str(r["source_id"]) for r in json.loads(old)["data"]}:
        raise ValueError("Field overlaps calibration stars")
    prior_code=checked(ROOT/"BKL046-F656N-NGC6440-DQ-selezione-20261204"/"seleziona.py",DQ).read_text(encoding="utf-8")
    node=next(f for f in parse(prior_code).body if isinstance(f,FunctionDef) and f.name=="mask_support")
    yy,xx=np.mgrid[-7:8,-7:8]
    def require(ok,message):
        if not ok:
            raise ValueError(message)
    isolated=dict(np=np,xx=xx,yy=yy,RING=ring,require=require)
    exec(compile("".join(prior_code.splitlines(keepends=True)[node.lineno-1:node.end_lineno]),"<held DQ selector>","exec"),isolated)
    mask_support=isolated["mask_support"]
    data={}
    for spec in inputs["files"]:
        path=checked(HERE/spec["file"],spec["sha256"])
        if path.stat().st_size!=spec["bytes"]:
            raise ValueError("Unexpected FLC size")
        root=spec["root"]
        data[root]={}
        with fits.open(path,memmap=True,do_not_scale_image_data=True) as hd,warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=FITSFixedWarning)
            for version in (1,2):
                sci=hd["SCI",version]
                dq=hd["DQ",version]
                chip=sci.header["CCDCHIP"]
                if dq.shape!=sci.shape or chip not in (1,2) or sci.shape[1]!=4096 or dq.header["BITPIX"]!=16 or \
                   dq.header.get("BSCALE",1)!=1:
                    raise ValueError("FLC detector shape or DQ scaling differs")
                dims=tuple(reversed(sci.shape))
                wcs=WCS(sci.header,hd).celestial
                xy,inside=geo["project"](stars,(wcs,dims,{"mjd":hd[0].header["EXPSTART"]}))
                values=np.asarray(dq.data,dtype=np.int32)+dq.header.get("BZERO",0)
                data[root][chip]=(xy,inside,mask_support(values,xy,inside))
    a,b=signed_plan["pair"]
    result={}
    pooled={r:np.zeros(len(ids),dtype=bool) for r in ("projected",*ring)}
    groups={}
    for chip in (1,2):
        _,first_inside,first_dq=data[a][chip]
        xb,second_inside,second_dq=data[b][chip]
        common=first_inside&second_inside
        for i in np.flatnonzero(common):
            if i in groups:
                raise ValueError("Repeated source across same-chip comparisons")
            groups[i]=split(xb[i])
        statuses={"projected":common,**{r:common&first_dq[r]&second_dq[r] for r in ring}}
        counts={}
        for key,mask in statuses.items():
            pooled[key]|=mask
            tally=Counter(groups[i] for i in np.flatnonzero(mask))
            counts[str(key)]=[tally[n] for n in range(3)]
        result[str(chip)]=counts
    sums={}
    for key,mask in pooled.items():
        tally=Counter(groups[i] for i in np.flatnonzero(mask))
        counts=[tally[n] for n in range(3)]
        sums[str(key)]=dict(groups=counts,minimum=min(counts),stars=int(mask.sum()))
    outcome=dict(schema="BKL046_F656N_S308_PHYSICAL_DQ_SUPPORT_V1",planSha256=PLAN,inputsSha256=INGRESS,
                 pair=[a,b],countsByChip=result,pooledCountsDiagnostic=sums,sharedGaiaWithCalibration=0,
                 thresholdPerGroup=signed_plan["requiredPerGroup"],fitsPixels="DQ checked in both full FLC; no science fitting",
                 crossChipCalibrationQualified=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(outcome,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
    print(json.dumps(sums,separators=(",",":")))

if __name__=="__main__":
    main()

