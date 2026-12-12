"""Measure UVIS2 support for the public HH666 half before opening TR16 science."""
from ast import FunctionDef, parse
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
import warnings

ROOT=Path(__file__).parent.parent
HERE=Path(__file__).parent
GAIA="b1cb06a9436ee6111986cf1a4cb7e2e76e5e250aa0306401bb987246bc407605"
READER="2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206"
PROFILER="5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659"
FRAMES={
    "icdha9ctq":"53c4ae8c44b321c591c50eed243f574c86f8ff56b6d6d7c11a4b0daf200e1231",
    "icdha9cwq":"9ce0c6fdd09d31219a8dd68b272f0770a84fbd4622e9ba69ae2a06b4f3ebbed7",
}


def pinned(path,wanted):
    with path.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=wanted:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def main():
    runtime,scipy,output=map(Path,sys.argv[1:])
    sys.path[:0]=[str(runtime),str(scipy)]
    reader=pinned(ROOT/"BKL046-F656N-NGC6440-intervalli-profilo-v710/verifica.py",READER)
    original=sys.argv
    try:
        sys.argv=[str(reader),str(ROOT),str(runtime)]
        v=runpy.run_path(str(reader))
    finally:
        sys.argv=original
    fit=pinned(ROOT/"BKL046-F656N-30Dor-profilo-stellare-v707/profili.py",PROFILER)
    p=runpy.run_path(str(fit),init_globals={key:v[key] for key in ("np","fits","WCS","Time","cKDTree","least_squares")})
    ns=p["namespace"]
    aper=ns(ROOT/"BKL046-F656N-30Dor-apertura-frazionaria-v704/apertura.py",p["APERTURE"])
    vis=ROOT/"BKL046-F656N-verifica-visite-30Dor-v702"
    ref=ns(vis/"verifica.py",aper["ANALYSIS"])
    selector=ns(vis/"seleziona.py",ref["SELECTION"])
    prior_ids,_=selector["catalogue"](vis/"gaia-mast-response.json")
    ids,tracks,catalogue_count=v["catalogue"](HERE/"gaia-response.json",GAIA)
    if set(ids)&set(prior_ids):
        raise ValueError("Calibration and verification share Gaia IDs")
    engine_path=ROOT/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py"
    engine=ns(engine_path,p["ENGINE"])
    pam=v["fits"].getdata(pinned(ROOT/"BKL046-F656N-NGC6440-qualifica-UVIS1-20261205/UVIS1wfc3_map.fits",
                                 "308c90ce013750b1857450386e2002a092d3d69342351e3fa80e4115ee5d62cc"))
    source=pinned(engine_path,p["ENGINE"]).read_text(encoding="utf-8")
    node, = [e for e in parse(source).body if isinstance(e,FunctionDef) and e.name=="load"]
    loader="\n".join(source.splitlines()[node.lineno-1:node.end_lineno])
    if loader.count('h.header["CCDCHIP"]==2')!=1:
        raise ValueError("Detector anchor differs")
    engine["photometry"]=p["aperture"](aper["photocall"](engine["photometry"]),aper["fractions"])
    engine["FITS"]={key:(f"{key}_flc.fits",pin) for key,pin in FRAMES.items()}
    exec(compile(loader.replace('h.header["CCDCHIP"]==2','h.header["CCDCHIP"]==1'),str(engine_path),"exec"),engine)
    counters, outputs = {}, {}
    for key,pin in FRAMES.items():
        path=pinned(HERE/f"{key}_flc.fits",pin)
        header=v["fits"].getheader(path)
        exact=(header["ROOTNAME"].lower(),int(header["PROPOSID"]),header["FILTER"],
               header["EXPTIME"],header["PCTECORR"],header["SUBARRAY"])
        if exact!=(key,13390,"F656N",510.0,"COMPLETE",False):
            raise ValueError(f"Wrong product for {key}")
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=v["FITSFixedWarning"])
            _, measured=engine["load"](HERE,key,ids,tracks,pam)
        keep={sid:values[3] for sid,values in measured.items() if 3 in values and "stamp" in values[3]}
        counts=Counter(p["split"](value["xy"]) for value in keep.values())
        counters[key]={"date":header["DATE-OBS"],"fileSha256":pin,"profileStamps":len(keep),
                       "byGroup":[counts[i] for i in range(3)]}
        outputs[key]=keep
    a,b=outputs.values()
    shared=a.keys()&b.keys()
    group=Counter(p["split"](b[s]["xy"]) for s in shared)
    report=dict(schema="BKL046_HH666_UVIS1_PUBLIC_SIDE_PHOTOMETRIC_SCREEN_V1",
                gaiaSources=catalogue_count,gaiaEligible=len(ids),sharedGaiaWith30Dor=0,
                exposures=counters,sameVisitCommonStamps=len(shared),
                sameVisitCommonBySecondExposureGroup=[group[i] for i in range(3)],
                independentVisitsCompared=False,restrictedTr16PixelsRead=False,
                scientificClosures=0,pixInsightStarted=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    main()
