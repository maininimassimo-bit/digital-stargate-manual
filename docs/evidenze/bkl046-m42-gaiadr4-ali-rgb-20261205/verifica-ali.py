"""Compare the native RGB residual with and without the bright core on matched stars."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
ORIGINAL=HERE.parent/"BKL046-M42-GaiaDR4-rosso-blu-20261205"
SOURCE_PIN="b50badd92d489d915fa94b0a835542a833398015fbef8fe5ebf3754b85490e42"
BASELINE_PIN="3630a72267a0dca467fa5b3a84a8b72496cdf7f3b17a4cd6fa1c1f53f72f43f3"
SHAPES=((0,7),(3,7),(5,9))


def pinned(path,wanted):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def once(source,before,after):
    if source.count(before)!=1:
        raise ValueError(f"Source layout differs: {before}")
    return source.replace(before,after,1)


def main():
    dep,vc,out=sys.argv[1:]
    sys.path.insert(0,dep)
    import numpy as np
    original=ORIGINAL/"verifica-rgb.py"
    source=pinned(original,SOURCE_PIN).decode()
    base=json.loads(pinned(ORIGINAL/"riscontro.json",BASELINE_PIN))
    summary=[]
    captures={}
    for lower,upper in SHAPES:
        changed=once(source,"    if not np.allclose(measured[:,:,1:3],original[:,:,1,1,:],rtol=0,atol=0):",
                     f"    if {lower==0 and upper==7!r} and not np.allclose(measured[:,:,1:3],original[:,:,1,1,:],rtol=0,atol=0):")
        changed=once(changed,"    fit,held=supported&train,supported&~train",
                     "    capture(locals())\n    return\n    fit,held=supported&train,supported&~train")
        changed=once(changed,"cut=site & (sq<=49)",
                     f"cut=site & (sq<={upper**2}) & (sq>={lower**2})")
        def capture(row):
            recorded=row["measured"][:,:,[0,1,3]].copy()
            recorded[:,:,1]=row["measured"][:,:,1:3].mean(axis=-1)
            captures[(lower,upper)]=dict(adu=np.median(recorded,axis=1),valid=row["supported"].copy(),
                                           indices=row["train"].copy(),predicted=row["pred"].copy(),target=row["t"])
        sys.argv=[str(original),dep,vc,out]
        exec(compile(changed,str(original),"exec"),dict(__name__="__main__",__file__=str(original),capture=capture))

    disk=captures[(0,7)]
    idx=disk["target"]
    def residuals(data, valid):
        fitted=valid&data["indices"]
        selected=valid&~data["indices"]
        ratio=2.5*np.log10(data["predicted"][valid]/data["adu"][valid])
        deltas=ratio-np.median(ratio[fitted[valid]],axis=0)
        return deltas[list(np.flatnonzero(valid)).index(idx)],np.quantile(np.abs(deltas[selected[valid]]),.9,axis=0)
    if not np.allclose(residuals(disk,disk["valid"])[0],base["targetResidualMag"],rtol=0,atol=1e-12):
        raise ValueError("Frozen RGB result did not reproduce")
    for shape in SHAPES[1:]:
        data=captures[shape]
        valid=disk["valid"]&data["valid"]
        nfit=int((valid&disk["indices"]).sum())
        ntest=int((valid&~disk["indices"]).sum())
        row=dict(ringInnerOuterPx=list(shape),trainingCommon=nfit,heldCommon=ntest,targetEligible=bool(valid[idx]))
        if nfit>=10 and ntest>=10 and valid[idx]:
            before,p90before=residuals(disk,valid)
            after,p90after=residuals(data,valid)
            row.update(status="measured",targetDiskResidual=before.tolist(),targetWingResidual=after.tolist(),
                       residualChange=(after-before).tolist(),heldDiskP90=p90before.tolist(),heldWingP90=p90after.tolist())
            if shape==(3,7):
                row.update(targetWingToDiskFluxFraction=(data["adu"][idx]/disk["adu"][idx]).tolist(),
                           starsFitMedianWingToDiskFraction=np.median(
                               data["adu"][valid&disk["indices"]]/disk["adu"][valid&disk["indices"]],axis=0).tolist())
        else:
            row.update(status="insufficient_common_support")
        summary.append(row)
    report=dict(schema="BKL046_M42_GAIA_CFA_NATIVE_RGB_WING_RESIDUAL_V1",baselineSha256=BASELINE_PIN,
                methodSha256=SOURCE_PIN,channels=["R","G","B"],targetDr3SourceId=base["targetDr3SourceId"],
                rings=summary,detectorLinearityEstablished=False,scientificClosures=0)
    with Path(out).open("x",encoding="utf-8",newline="\n") as result:
        json.dump(report,result,sort_keys=True,indent=2,allow_nan=False)
        result.write("\n")
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    main()