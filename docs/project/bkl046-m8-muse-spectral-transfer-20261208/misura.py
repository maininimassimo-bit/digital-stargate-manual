"""Evaluate simple spectral corrections on spatial blocks held out of the fit."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN="61c5d0dbdf62cfa3c40b64afcba57aac0b5796113d518de35bf03bacf495065a"


def read(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return json.loads(blob)


def continuum_subtracted(np,raw,wave,windows):
    mask=np.logical_or.reduce([(wave>=lo)&(wave<=hi) for lo,hi in windows])
    base=np.column_stack((np.ones(len(wave)),(wave-6562.8)/50))
    return raw-(raw[:,mask] @ np.linalg.pinv(base[mask]).T) @ base.T


def fit_models(np,left,right,wave,mask,train,models,shifts):
    assert shifts[0]==0
    interpolated={delta:np.stack([np.interp(wave+delta,wave,row) for row in left])
                  for delta in shifts}
    fits={}
    for model in models:
        candidates=[]
        for shift in shifts if model in ("shift","shiftGain") else [0]:
            design=interpolated[shift][train][:,mask]
            target=right[train][:,mask]
            gain=1.0
            if model in ("gain","shiftGain"):
                power=np.sum(design*design)
                if power<=0:
                    continue
                gain=float(np.sum(design*target)/power)
                if not np.isfinite(gain) or gain<=0:
                    continue
            train_sse=float(np.sum((gain*design-target)**2))
            if np.isfinite(train_sse):
                candidates.append((train_sse,shift,gain))
        if candidates:
            loss,shift,gain=min(candidates,key=lambda row:row[0])
            fits[model]=dict(trainSse=loss,shiftAngstrom=shift,gain=gain)
    return fits,interpolated


def score(np,predicted,observed,identity,mask):
    delta=predicted[:,mask]-observed[:,mask]
    reference=identity[:,mask]-observed[:,mask]
    total=float(np.sum(delta**2))
    base=float(np.sum(reference**2))
    return dict(rms=float(np.sqrt(np.mean(delta**2))),sse=total,identitySse=base,
                rmsRatioToIdentity=float(np.sqrt(total/base)) if base else None,
                improved=total<base if base else None)


def evaluate(np,left,right,wave,train,held,train_mask,assessed,policy):
    fits,models=fit_models(np,left,right,wave,train_mask,train,policy["models"],policy["proposedShiftAngstrom"])
    out={}
    for model in policy["models"]:
        if model not in fits:
            out[model]=dict(status="REJECT_NONPOSITIVE_OR_RANK")
            continue
        fit=fits[model]
        pred=fit["gain"]*models[fit["shiftAngstrom"]][held]
        out[model]=dict(status="EVALUATED",**fit,held={label:score(np,pred,right[held],left[held],mask)
                                                     for label,mask in assessed.items()})
    return out


def main(runtime,spectra,spectrum_pin,spatial,output):
    sys.path.insert(0,str(runtime))
    import numpy as np
    policy=read(Path(__file__).with_name("protocollo.json"),PIN)
    spectra_data=read(spectra,spectrum_pin)
    folds=read(spatial,policy["inputs"]["spatialFolds"])
    assert spectra_data["parentSpectraSha256"]==policy["inputs"]["spectraResult"]
    assert spectra_data["protocolSha256"]==PIN
    wave=np.array(spectra_data["wave"])
    line_masks={name:abs(wave-center)<=policy["lineHalfWidthAngstrom"] for name,center in
        zip(("Nii6548","Halpha","Nii6583"),policy["wavelengthsAirAngstrom"],strict=True)}
    all_lines=np.logical_or.reduce(list(line_masks.values()))
    info=[]
    for pair,guarded in zip(spectra_data["pairs"],folds["pairs"],strict=True):
        assert (pair["left"],pair["right"])==(guarded["left"],guarded["right"])
        grids=[]
        for grid,base in zip(pair["grids"],guarded["grids"],strict=True):
            rows=grid["rows"]
            assert grid["phaseArcsec"]==base["phaseArcsec"] and len(rows)==base["originalBlocks"]
            lookup={tuple(row["cell"]):i for i,row in enumerate(rows)}
            assert len(lookup)==len(rows)
            left,right=[continuum_subtracted(np,np.array([row[key] for row in rows]),wave,
                        policy["continuumWindowsAirAngstrom"]) for key in ("left","right")]
            evaluated=[]
            for fold in base["folds"]:
                result={**fold}
                result.pop("metrics",None)
                if fold["status"]=="EVALUATED":
                    train,held=([lookup[tuple(c)] for c in fold[key]] for key in ("training","held"))
                    assert not set(train).intersection(held)
                    result["joint"]=evaluate(np,left,right,wave,train,held,all_lines,
                                             dict(allLines=all_lines,**line_masks),policy)
                    nii={key:mask for key,mask in line_masks.items() if key!="Halpha"}
                    nii["NiiDoublet"]=nii["Nii6548"]|nii["Nii6583"]
                    result["fitHalphaTestNii"]=evaluate(np,left,right,wave,train,held,line_masks["Halpha"],nii,policy)
                evaluated.append(result)
            grids.append(dict(phaseArcsec=grid["phaseArcsec"],folds=evaluated))
        info.append(dict(left=pair["left"],right=pair["right"],grids=grids))
    assert sum(len(grid["folds"]) for pair in info for grid in pair["grids"])==24
    assert sum(fold["status"]=="EVALUATED" for pair in info for grid in pair["grids"] for fold in grid["folds"])==8
    report=dict(schema="BKL046_M8_MUSE_SPECTRAL_TRANSFER_V1",pairs=info,
        protocolSha256=PIN,pairedSpectraSha256=spectrum_pin,spatialFoldsSha256=policy["inputs"]["spatialFolds"],
        heldOutcomesUsedForFit=False,independentFields=1,exactPsfQualified=False,absoluteCalibrationAccepted=False,
        nativeExecutions=0,scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    runtime,spectra,pin,spatial,output=sys.argv[1:]
    main(Path(runtime),Path(spectra),pin,Path(spatial),Path(output))