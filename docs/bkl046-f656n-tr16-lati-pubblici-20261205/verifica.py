"""Measure both chips of the three preselected public TR16 counterparts."""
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
READER="2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206"
PROFILER="5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659"
DATASETS=("ICDH06030","ICDH07030","ICDH08030")


def pinned(path,wanted):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=wanted:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def measure(chip, v, p, engine, loader, pam, folder, ids, tracks, files):
    if loader.count('h.header["CCDCHIP"]==2')!=1:
        raise ValueError("Detector anchor differs")
    text=loader.replace('h.header["CCDCHIP"]==2',f'h.header["CCDCHIP"]=={chip}')
    engine["FITS"]={row["name"].split("_")[0]:(row["name"],row["sha256"]) for row in files}
    exec(compile(text,"frozen-load-f656n","exec"),engine)
    exposures, outputs = {}, {}
    for key,(leaf,pin) in sorted(engine["FITS"].items()):
        path=pinned(folder/leaf,pin)
        header=v["fits"].getheader(path)
        exact=(header["ROOTNAME"].lower(),int(header["PROPOSID"]),header["FILTER"],
               header["PCTECORR"],header["SUBARRAY"])
        if exact!=(key,13390,"F656N","COMPLETE",False) or header["EXPTIME"]<=0:
            raise ValueError(f"Wrong product for {key}")
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=v["FITSFixedWarning"])
            _, measured=engine["load"](folder,key,ids,tracks,pam)
        keep={sid:values[3] for sid,values in measured.items() if 3 in values and "stamp" in values[3]}
        counts=Counter(p["split"](value["xy"]) for value in keep.values())
        exposures[key]={"date":header["DATE-OBS"],"fileSha256":pin,"exptimeSeconds":header["EXPTIME"],
                        "profileStamps":len(keep),"byGroup":[counts[i] for i in range(3)]}
        outputs[key]=keep
    a,b=outputs.values()
    shared=a.keys()&b.keys()
    group=Counter(p["split"](b[s]["xy"]) for s in shared)
    return dict(exposures=exposures,sameVisitCommonStamps=len(shared),
                sameVisitCommonBySecondExposureGroup=[group[i] for i in range(3)],
                maxSingleExposureStamps=max(r["profileStamps"] for r in exposures.values()))


def main():
    runtime,scipy,output=map(Path,sys.argv[1:4])
    pin=sys.argv[4]
    manifest=json.loads(pinned(HERE/"ingressi.json",pin).read_bytes())
    if tuple(manifest["datasets"])!=DATASETS or any(len(row["files"])!=2 for row in manifest["datasets"].values()):
        raise ValueError("Frozen cohort differs")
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
    engine_path=pinned(ROOT/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py",p["ENGINE"])
    engine=ns(engine_path,p["ENGINE"])
    engine["photometry"]=p["aperture"](aper["photocall"](engine["photometry"]),aper["fractions"])
    source=engine_path.read_text(encoding="utf-8")
    node, = [e for e in parse(source).body if isinstance(e,FunctionDef) and e.name=="load"]
    loader="\n".join(source.splitlines()[node.lineno-1:node.end_lineno])
    pam={
        1:v["fits"].getdata(pinned(ROOT/"BKL046-F656N-NGC6440-qualifica-UVIS1-20261205/UVIS1wfc3_map.fits",
                                    "308c90ce013750b1857450386e2002a092d3d69342351e3fa80e4115ee5d62cc")),
        2:v["fits"].getdata(pinned(ROOT/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",p["PAM"])),
    }
    results={}
    for dataset,row in manifest["datasets"].items():
        folder=HERE/dataset
        ids,tracks,catalogue_count=v["catalogue"](folder/"gaia-response.json",row["gaiaSha256"])
        if set(ids)&set(prior_ids):
            raise ValueError("Calibration and verification share Gaia IDs")
        results[dataset]={"gaiaSources":catalogue_count,"gaiaEligible":len(ids),
                          "chips":{chip:measure(chip,v,p,engine,loader,pam[chip],folder,ids,tracks,row["files"])
                                   for chip in (1,2)}}
    report=dict(schema="BKL046_TR16_PUBLIC_COUNTERPARTS_PHOTOMETRIC_SCREEN_V1",
                inputManifestSha256=pin,datasets=results,sharedGaiaWith30Dor=0,
                independentVisitsCompared=False,restrictedTr16PixelsRead=False,
                scientificClosures=0,pixInsightStarted=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    main()
