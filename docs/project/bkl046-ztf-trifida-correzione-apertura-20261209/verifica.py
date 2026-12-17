"""Compare ZTF aperture magnitudes with PS1 after a sector-held-out correction."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

import numpy as np


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ZP=BASE/"BKL046-ZTF-Trifida-ZeroPoint-20261209"
REPEAT=BASE/"BKL046-ZTF-Trifida-Ritagli-Estesi-20261209"
FIRST=BASE/"BKL046-ZTF-Trifida-Fotometria-Centro-20261209"
RECIPES=("unconvolved","header","trainingMoments")


def read(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def replay_shape(path):
    digest="3e3bfb99473ad30aa86118fcaa3e6c8447e39518cbf49592b9f984657449362e"
    text=read(path,digest).decode("utf-8")
    modifications=(
        ("ratios, moments = [], []","ratios, moments, fluxes = [], [], []"),
        ('moments.append(pair[1]["varianceArcsec2"]-pair[0]["varianceArcsec2"])',
         'moments.append(pair[1]["varianceArcsec2"]-pair[0]["varianceArcsec2"])\n'
         '                    fluxes.append({r:[p["referenceDn"],p["treatedDn"]] for r,p in result["flux"].items()})'),
        ("append(dict(id=id_, ratios=ratios, moments=moments))","append(dict(id=id_, ratios=ratios, moments=moments, fluxes=fluxes))"),
        ('"statistics": comparison, "test": test,','"statistics": comparison, "test": test, "auditTrain": train,'),
    )
    for before,after in modifications:
        if text.count(before)!=1:
            raise ValueError("Frozen experiment does not match flux recorder")
        text=text.replace(before,after)
    namespace={"__name__":"archived_aperture_flux","__file__":str(path)}
    exec(compile(text,str(path),"exec"),namespace)
    return namespace


def replay(folder,root,code_pin,result_pin):
    path=folder/("misura.py" if folder==REPEAT else "verifica.py")
    read(path,code_pin)
    expected=json.loads(read(folder/"riscontro.json",result_pin))["result"]
    program=runpy.run_path(str(path))
    def loader(path):
        file=Path(path)
        if file.name=="collauda-flusso.py":
            return replay_shape(file)
        return runpy.run_path(str(file))
    program["main"].__globals__["runpy"]=SimpleNamespace(run_path=loader)
    result=program["main"](root)["result"]
    audit=[]
    for fold in result["comparison"]["folds"]:
        train=fold.pop("auditTrain")
        test=[dict(row) for row in fold["test"]]
        for row in fold["test"]:
            row.pop("fluxes")
        audit.append(dict(group=fold["trainingGroup"],train=train,test=test))
    if json.loads(json.dumps(result,allow_nan=False))!=expected:
        raise ValueError("Recorded fluxes do not reproduce the frozen study")
    return result["referenceIds"],audit


def ps1_catalog(photometry,root,ids):
    colours,unused,number=photometry["match_ps1"](photometry["load_gaia"](root,ids))
    ps1=csv.DictReader(StringIO(read(ZP/"ps1-dr2.csv",
        "76ce2d3153f798fcb183ae43f60e70b155d1b40ada7ab25fa03e3df20b89070e").decode("utf-8")))
    rmag={row["objID"]:float(row["rMeanPSFMag"]) for row in ps1}
    return {ident:dict(row,r=rmag[row["ps1"]]) for ident,row in colours.items()},number


def compute(rows, refs, header, index,radius,epoch):
    v=np.asarray([row["fluxes"][index][radius][epoch] for row in rows])
    if not np.all(np.isfinite(v)&(v>0)):
        raise ValueError("Nonpositive flux in frozen aperture")
    external=np.asarray([refs[row["id"]]["r"] for row in rows])
    colour=np.asarray([refs[row["id"]]["gMinusR"] for row in rows])
    return -2.5*np.log10(v)+header["zero"]+header["coefficient"]*colour-external


def metrics(values):
    return dict(median=float(np.median(values)),p90Abs=float(np.quantile(np.abs(values),.9)))


def evaluate(audit,nights,refs,header):
    rows=[]
    for fold in audit:
        train,test=([row for row in fold[label] if row["id"] in refs] for label in ("train","test"))
        if {row["id"] for row in train}&{row["id"] for row in test}:
            raise ValueError("A PS1 calibrator overlaps the held-out sectors")
        out=dict(group=fold["group"],train=len(train),test=len(test),epochs=[])
        if min(len(train),len(test))>=5:
            for epoch,stamp in enumerate(nights):
                evaluated={}
                for i,recipe in enumerate(RECIPES):
                    metrics_by_aperture={}
                    for radius in ("3","7"):
                        anchor=compute(train,refs,header[stamp],i,radius,epoch)
                        correction=-float(np.median(anchor))
                        residual=compute(test,refs,header[stamp],i,radius,epoch)
                        metrics_by_aperture[radius]=dict(correctionMag=correction,
                            before=metrics(residual),after=metrics(residual+correction))
                    evaluated[recipe]=metrics_by_aperture
                out["epochs"].append(dict(stamp=stamp,recipes=evaluated))
        rows.append(out)
    return rows


def main(root):
    read(ZP/"verifica.py","cc4ef8e69e18f450ab5bc0250305346f4a7e12782a57c3843dc45f483b08390b")
    photometry=runpy.run_path(str(ZP/"verifica.py"))
    pairs=[
        replay(FIRST,root,"a52b7aa3ca805bc3f6079ea034c056b4ed64181804556d568925e86f4df3cf5b",
               "b406d8bda37f35885b4a4b14f672d4d6e01678a54900d7592c1e7354098a5ee9"),
        replay(REPEAT,root,"eee2cf34e6b7e4125386ef8e2bb69056ebe87cfb26135dc90e06c01096e3c332",
               "a7cc466dcd951d6cb7d07d66be11367652d5ec371c73ba221a5878befbc435d3"),
    ]
    stars={row["id"] for _,folds in pairs for fold in folds for label in ("train","test") for row in fold[label]}
    refs,ps1_count=ps1_catalog(photometry,root,stars)
    headers=photometry["zero_points"](root)
    return dict(schema="BKL046_TRIFID_SECTOR_HELDOUT_PS1_APERTURE_CORRECTION_V1",
                pairs=[dict(referenceIds=nights,folds=evaluate(audit,nights,refs,headers)) for nights,audit in pairs],
                replayedFrozenPhotometry=True, ps1CatalogueRows=ps1_count,ps1Matched=len(refs),
                fitAndHoldoutMinimum=5, calibration="per epoch, recipe and aperture, on the opposite sectors",
                independentAbsoluteFluxValidation=False,nativeExecutions=0,scientificClosure=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
