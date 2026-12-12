from hashlib import sha256
import json
from pathlib import Path
import sys

STORE, LOCAL, DEPS, OUT = map(Path, sys.argv[1:])
BASE_DIR = "BKL046-MARS-ZTF-validazione-2d-20261204"
BASE_SHA = "eb2090b2b97f2024229ffcf0f5c802427a0d3cf5e8c202a8892938e719e3c3de"
CAL_DIR = "BKL046-MARS-ZTF-oracolo-registrazione-20261203"
CAL_SHA = "9a7aa8afe1cf4418c0edd6b5cb78ac4be90377771a84d804978afd2dedcf4f9a"


def read(path, pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs for {path.name}")
    return raw


def change(text, old, new):
    if text.count(old)!=1:
        raise ValueError(f"Unexpected seam: {old}")
    return text.replace(old,new)


def wrapper(base_transform, original):
    source=base_transform(original)
    source=change(source, '    def model(test,gain,dx,dy):', '''    # Checkerboard sectors, with a 28 pixel guard between opposing stamps.
    preliminary=(sector//cells+sector%cells)%2==0
    cross=(np.abs(cx[:,None]-cx[None,:])<=28)&(np.abs(cy[:,None]-cy[None,:])<=28)
    intersects=np.any(cross&(preliminary[:,None]!=preliminary[None,:]),axis=1)
    train=preliminary&~intersects
    held=~preliminary&~intersects
    affine_basis=np.column_stack([np.ones(len(stars)),u_field,v_field])
    if train.sum()<80 or held.sum()<80 or np.linalg.matrix_rank(affine_basis[train])!=3:
        raise ValueError("Insufficient independent spatial holdout")

    def model(test,gain,dx,dy):''')
    source=change(source, '        summary={}\n        for name,w in weights.items():',
                          '        summary={}\n        selected_gain={}\n        model_shift=None\n        for name,w in weights.items():')
    source=change(source, '            error=abs(100*(amp-gain))',
                          '            error=abs(100*(amp-gain))\n            selected_gain[name]=error')
    source=change(source, '''                    stats["sectorShiftErrorP95Px"]=by_sector(distance)''',
        '''                    stats["sectorShiftErrorP95Px"]=by_sector(distance)
                    model_shift=shifts''')
    source=change(source,'        return summary','''        # Learn the registration map on calibration stamps only. Score gain on
        # validation stamps with disjoint raw pixel support.
        mapping=np.linalg.lstsq(affine_basis[train],model_shift[train],rcond=None)[0]
        predicted=affine_basis[held]@mapping
        measured=float(np.percentile(np.linalg.norm(predicted,axis=1),95))
        threshold=settings["thresholdsPx"][field]
        truth=float(np.percentile(np.hypot(dx[held],dy[held]),95))
        label=("GAIN_ONLY" if measured<=threshold else
               "SHIFT_AND_CURVATURE" if measured>=2*threshold else "INCONCLUSIVE")
        by_model={name:float(np.percentile(error[held],95)) for name,error in selected_gain.items()}
        chosen={"GAIN_ONLY":"gainOnly","SHIFT_AND_CURVATURE":"shiftAndCurvature"}.get(label)
        summary["selector"]=dict(selected=label,calibrationAnchors=int(train.sum()),
            validationAnchors=int(held.sum()),overlappingAnchorsExcluded=int(intersects.sum()),
            predictedShiftP95Px=measured,trueShiftP95Px=truth,
            validationGainErrorP95Pp=by_model,
            chosenGainErrorP95Pp=by_model[chosen] if chosen else None,
            selectionRegretPp=by_model[chosen]-min(by_model["gainOnly"],by_model["shiftAndCurvature"])
                if chosen else None)
        return summary''')
    source=change(source,'    for method in settings["kernels"]:\n        for name in settings["scenarios"]:',
        '''    for method in settings["kernels"]:
        for scale in settings["shiftFactors"]:
            name="holdout_mix"
            moved=scale>0
            gain_scale=-1 if method=="cubicKeys" else 1''')
    source=change(source,'            displaced=name in {"position_only","full"}\n            changed_gain=name in {"offset_and_gain","full"}',
                          '            displaced=moved\n            changed_gain=True')
    source=change(source,'            if displaced:\n                map_x=','            dx,dy,gain=scale*dx,scale*dy,gain_scale*gain\n            if displaced:\n                map_x=')
    source=change(source,'                changed=np.zeros_like(ref)\n                for x0',
                          '                map_x,map_y=scale*map_x,scale*map_y\n                changed=np.zeros_like(ref)\n                for x0')
    source=change(source,'"scenario":name,"trueShiftRangePx":','"scenario":name,"injectedShiftFactor":scale,"trueShiftRangePx":')
    return source


def main():
    path=STORE/BASE_DIR/"verifica.py"
    source=read(path,BASE_SHA).decode()
    cal=read(STORE/CAL_DIR/"riscontro.json",CAL_SHA)
    cases=json.loads(cal)["fields"]
    thresholds={field:max(row["scores"]["shiftAndCurvature"]["p95VectorShiftErrorPx"]
                    for row in cases[field]["cases"] if row["trueShiftPx"]==[0,0]) for field in ("Orion","M20")}
    base={"__name__":"archived_bidimensional_experiment"}
    exec(compile(source,str(path),"exec"),base)
    base.update(STORE=STORE,LOCAL=LOCAL,DEPS=DEPS,OUT=OUT)
    base_transform=base["transform"]
    base["transform"]=lambda original:wrapper(base_transform,original)
    experiment=base["EXPERIMENT"]
    experiment.pop("scenarios")
    experiment.update(shiftFactors=[0,0.015,0.03,0.06,0.10,0.18,0.30,0.55,0.90],
                backgroundPeriodsPx=[97,181],backgroundAmplitudeDn=[37,21],
                xShiftField=[-0.037,0.042],yShiftField=[-0.041,-0.025],
                nativeThresholdsApproved=False,guardPixels=28,partition="4x4 checkerboard",
                thresholdsPx=thresholds,calibrationEvidenceSha256=sha256(cal).hexdigest(),
                decision=["gainOnly below one calibration P95", "two calibration P95 to select curvature", 
                          "retain both fits for intermediate cases"])
    # The archived main creates the output only after all calculations succeed.
    base["main"]()

if __name__=="__main__":
    main()
