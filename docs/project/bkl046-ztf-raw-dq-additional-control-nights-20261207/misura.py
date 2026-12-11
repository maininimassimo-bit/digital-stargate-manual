"""Replay the frozen DQ-bit comparison on two additional ZTF control nights."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ARCHIVE=Path(r"U:\coordinatore-r4-bkl046\BKL046-ZTF-Raw-Rumore-DQ-Notti-Indipendenti-20261207")
PREVIOUS=BASE/"BKL046-ZTF-Raw-Rumore-DQ-20261207"
BITS=BASE/"BKL046-ZTF-Raw-Rumore-DQ-Componenti-20261207"
PREVIOUS_SHA="a478cbda5e4f9af7ccb6062edd2633908f9af9b1469fb16c4ed3c44f78f66e1a"
BITS_SHA="a33e845981a989b28a185af176f8b1af909429099ac09dbdfadd6a35c173b6dc"
PREVIOUS_INPUTS="c3ad5589ae6fac3424f43cbcf05f88c02e8954ce0130ada89f5cf0b6451f54d4"
BRIGHT="20180622292558"
CONTROLS=("20180619292442","20180708267083")
CCDS=(8,12,14,15)


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return sha256(value).hexdigest()


def read(path,sha):
    value=path.read_bytes()
    need(digest(value)==sha,f"Pin differs: {path.name}")
    return value


def store(path,value):
    with path.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(value,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


def freeze(api,fits,np):
    records=[]
    for ref in CONTROLS:
        for ccd in CCDS:
            file=api["name"](ref,ccd)
            partial=ARCHIVE/(file+".partial")
            final=ARCHIVE/file
            need(final.exists()!=partial.exists(),"Ambiguous download")
            raw=(partial if partial.exists() else final).read_bytes()
            data,h=api["value_mask"](raw,ref,ccd,fits,np)
            need(len(raw)==18941760 and np.count_nonzero(data==0)>0,"Mask not complete")
            records.append(dict(ref=ref,ccd=ccd,file=file,obsjd=h["OBSJD"],bytes=len(raw),sha256=digest(raw),
                                url=f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/2018/{ref[4:8]}/{ref[8:]}/{file}"))
    for entry in records:
        partial=ARCHIVE/(entry["file"]+".partial")
        if partial.exists():
            read(partial,entry["sha256"])
            partial.rename(ARCHIVE/entry["file"])
    store(HERE/"inputs.json",dict(images=records))


def cuts(api):
    anchor=api["ANCHOR"]
    rows=json.loads(read(anchor/"acquisizione-v3.json",api["ANCHOR_PIN"]))["inputs"]
    science={r["referenceId"]:(anchor/"ritagli"/r["path"],r["sha256"]) for r in rows if r["role"]=="science"}
    selected={(r,8):science[r] for r in (BRIGHT,*CONTROLS)}
    relative,sha=api["PINS"]["controls"]
    controls=BASE/relative
    for row in json.loads(read(controls,sha))["cutouts"]:
        if row["exposure"] in (BRIGHT,*CONTROLS) and row["role"]=="sciimg":
            selected[(row["exposure"],row["ccd"])]=(controls.parent/"ritagli"/row["name"],row["sha256"])
    need(set(selected)=={(r,c) for r in (BRIGHT,*CONTROLS) for c in CCDS},"Missing matched science cutout")
    return selected


def prepare(api,row,root,raw,cut,loaders,fits,WCS,np):
    key=row["ref"],row["ccd"]
    # Set only the isolated runpy module's current mask root; the pinned source is not modified.
    api["setup"].__globals__["DATA"]=root
    pose=api["setup"](row,raw,cut,loaders,fits,WCS,np)
    value=read(root/row["file"],row["sha256"])
    pose["dq"],_=api["value_mask"](value,*key,fits,np)
    return pose


def main(api,output,fits,WCS,np):
    read(BITS/"misura.py",BITS_SHA)
    bits=runpy.run_path(str(BITS/"misura.py"))
    originals=json.loads(read(PREVIOUS/"inputs.json",PREVIOUS_INPUTS))["images"]
    original_masks={(row["ref"],row["ccd"]):row for row in originals}
    local_bytes=(HERE/"inputs.json").read_bytes()
    new=json.loads(local_bytes)["images"]
    need([(row["ref"],row["ccd"]) for row in new]==[(r,c) for r in CONTROLS for c in CCDS],"Unexpected mask roster")
    check_masks={(row["ref"],row["ccd"]):row for row in new}
    paths={}
    for label,(relative,sha) in api["PINS"].items():
        paths[label]=BASE/relative
        read(paths[label],sha)
    sources={(row["ref"],row["ccd"]):row for row in json.loads(
        read(paths["rawSources"],api["PINS"]["rawSources"][1]))["raw"]}
    loaders=[runpy.run_path(str(paths[key])) for key in ("rawLoader","noiseLoader","wcs")]
    science=cuts(api)
    reports=[]
    bright_mask_root=api["DATA"]
    for ccd in CCDS:
        key=BRIGHT,ccd
        bright=prepare(api,original_masks[key],bright_mask_root,sources[key],science[key],loaders,fits,WCS,np)
        for ref in CONTROLS:
            key=ref,ccd
            quiet=prepare(api,check_masks[key],ARCHIVE,sources[key],science[key],loaders,fits,WCS,np)
            control=dict(ccd=ccd,control=ref,images=[bright["identity"],quiet["identity"]])
            try:
                baseline=api["supported_cells"](bright,quiet,loaders[1],np)
            except ValueError as exc:
                if not str(exc).startswith("Too few joint DQ cells"):
                    raise
                reports.append(dict(control,qualified=False,reason=str(exc)))
                continue
            assessment=bits["assess"](bright,quiet,api,loaders[1],baseline,np)
            reports.append(dict(control,qualified=True,support=baseline["support"],**assessment))
    report=dict(schema="BKL046_ZTF_RAW_DQ_SOURCE_OTHER_BITS_ADDITIONAL_NIGHTS_V1",bright=BRIGHT,
                controlNights=CONTROLS,maskManifestSha256=digest(local_bytes),sharedBrightManifestSha256=PREVIOUS_INPUTS,
                methodPins=dict(previousDq=PREVIOUS_SHA,dqComponents=BITS_SHA),comparisons=reports,
                usesSameBrightExposure=True,scientificClosures=0,nativeExecutions=0)
    store(output,report)


if __name__=="__main__":
    sys.path.insert(0,str(BASE/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    import astropy
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need(np.__version__=="2.3.5" and astropy.__version__=="7.2.0","Scientific runtime differs")
    read(PREVIOUS/"misura.py",PREVIOUS_SHA)
    api=runpy.run_path(str(PREVIOUS/"misura.py"))
    if sys.argv[1:] == ["freeze"]:
        freeze(api,fits,np)
    else:
        main(api,Path(sys.argv[1]),fits,WCS,np)
