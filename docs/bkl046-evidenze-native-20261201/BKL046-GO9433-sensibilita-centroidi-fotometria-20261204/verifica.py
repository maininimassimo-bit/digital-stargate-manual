"""Check GO-9433 forced peaks against local parent-profile centering freedom."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "BKL046-GO9433-flusso-forzato-picchi-20261204"
PIN = "b7050d90a56488b6c8dd6210f5af25001c19d96e213bbdb9963965d1c78f3b46"
MODEL_STEP = .10
DESCRIPTIVE_SHIFT_LIMIT = .25


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Original source anchor changed: {old}")
    return text.replace(old, new)


def compile_fit():
    raw=(SOURCE/"verifica.py").read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Pinned forced-fit source changed")
    module=raw.decode()
    module=replace(module,"    def fit(spec,centres,exposure):","    def fit(spec,centres,exposure,allow_shift):")
    module=replace(module,"        for c in centres:",
                   "        for c in centres:\n            margin=MODEL_STEP")
    module=replace(module,"(x-c[0]>=-12.5)&(x-c[0]<12.5)&(y-c[1]>=-12.5)&(y-c[1]<12.5)",
                   "(x-c[0]>=-12.5+margin)&(x-c[0]<12.5-margin)&(y-c[1]>=-12.5+margin)&(y-c[1]<12.5-margin)")
    module=replace(module,"        n=int(use.sum())","        n=int(use.sum())\n        dof=10 if allow_shift else 6")
    module=replace(module,"        diagonal=sigma[use].astype(float)",'''        derivatives=[]
        if allow_shift:
            for c in centres[:2]:
                model=epsf["psf_at"](np,psfs,c,chip)
                dx,dy=(x-c[0])[use],(y-c[1])[use]
                sample=epsf["sample"]
                derivatives.append((sample(np,model,dx-MODEL_STEP,dy)-sample(np,model,dx+MODEL_STEP,dy))/(2*MODEL_STEP))
                derivatives.append((sample(np,model,dx,dy-MODEL_STEP)-sample(np,model,dx,dy+MODEL_STEP))/(2*MODEL_STEP))
        diagonal=sigma[use].astype(float)''')
    module=replace(module,"(y-origin[1])[use]/6))/diagonal[:,None]",
                   "(y-origin[1])[use]/6,*derivatives))/diagonal[:,None]")
    module=replace(module,"design[:,[0,1,3,4,5]]","np.delete(design,2,axis=1)")
    module=replace(module,"if rank!=6 or rank0!=5:","if rank!=dof or rank0!=dof-1:")
    module=replace(module,"        alternative=float(np.sum",'''        inferred_shifts=[]
        if allow_shift:
            physical=beta/norms
            for index in range(2):
                inferred_shifts.append(float(np.linalg.norm(physical[6+2*index:8+2*index])/abs(physical[index]))
                                       if physical[index]!=0 else None)
        alternative=float(np.sum''')
    module=replace(module,"reducedDiagonalChiSquare=alternative/(n-6),condition=float(sing[0]/sing[-1]))",
                   "reducedDiagonalChiSquare=alternative/(n-dof),condition=float(sing[0]/sing[-1]),"
                   "inferredParentShiftPixels=inferred_shifts)")
    module=replace(module,"    records=[]",'''    def variants(spec,centres,exposure):
        return dict(fixed=fit(spec,centres,exposure,False),shifted=fit(spec,centres,exposure,True))

    records=[]''')
    module=replace(module,"**fit(short_data[visit][chip],centres,10)","**variants(short_data[visit][chip],centres,10)")
    module=replace(module,"**fit(images[chip],guess,340)","**variants(images[chip],guess,340)")
    start=module.index("    summary={}")
    end=module.index('\n\nif __name__=="__main__":',start)
    module=module[:start]+'''    with report.open("x", encoding="utf-8") as file:
        json.dump(records,file,allow_nan=False)
'''+module[end:]
    scope=dict(__file__=str(SOURCE/"verifica.py"),__name__="centroid_sensitivity",MODEL_STEP=MODEL_STEP)
    exec(compile(module,scope["__file__"],"exec"),scope)
    return scope["main"]


def summarize(records):
    output={}
    for group in sorted({record["evidenceClass"] for record in records}):
        rows=[item for record in records if record["evidenceClass"]==group for item in record["measurements"]]
        output[group]={}
        for sec in (10,340):
            rows_at_time=[row for row in rows if row["seconds"]==sec]
            compared=[row for row in rows_at_time if row["fixed"]["state"]==row["shifted"]["state"]=="MEASURED"]
            fixed=[row["fixed"] for row in compared]
            varied=[row["shifted"] for row in compared]
            stable=[row for row in varied if all(value is not None and value<=DESCRIPTIVE_SHIFT_LIMIT
                                                  for value in row["inferredParentShiftPixels"])]
            output[group][str(sec)]=dict(
                total=len(rows_at_time), paired=len(compared), fixedPositive=sum(row["signedElectronsPerSecond"]>0 for row in fixed),
                variedPositive=sum(row["signedElectronsPerSecond"]>0 for row in varied),
                fixedMedianElectronsPerSecond=median(row["signedElectronsPerSecond"] for row in fixed),
                variedMedianElectronsPerSecond=median(row["signedElectronsPerSecond"] for row in varied),
                fixedMedianReducedChiSquare=median(row["reducedDiagonalChiSquare"] for row in fixed),
                variedMedianReducedChiSquare=median(row["reducedDiagonalChiSquare"] for row in varied),
                bothInferredShiftsWithinQuarterPixel=len(stable))
    return output


def main():
    report,scratch=map(Path,sys.argv[1:])
    if scratch.drive!="O:" or scratch.exists():
        raise ValueError("Scratch must be a new file on O:")
    fit=compile_fit()
    old_args=sys.argv
    try:
        sys.argv=[old_args[0],str(scratch)]
        fit()
        records=json.loads(scratch.read_bytes())
    finally:
        sys.argv=old_args
        scratch.unlink(missing_ok=True)
    data=dict(schema="BKL046_GO9433_LOCAL_CENTROID_PROFILE_SENSITIVITY_V1", fitSourceSha256=PIN, records=records,
              derivativeHalfStepPixels=MODEL_STEP, descriptiveShiftLimitPixels=DESCRIPTIVE_SHIFT_LIMIT,
              summary=summarize(records), scientificClosures=0, nativeExecutions=0,
              fullNoiseCovarianceQualified=False, falseSplitRateQualified=False)
    with report.open("x",encoding="utf-8") as out:
        json.dump(data,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps(data["summary"]))


if __name__=="__main__":
    main()
