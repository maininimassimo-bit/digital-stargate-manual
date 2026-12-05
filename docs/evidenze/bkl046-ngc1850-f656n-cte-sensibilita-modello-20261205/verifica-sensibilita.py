"""Evaluate alternate published FLT CTE coefficients without changing measured flux."""
from hashlib import sha256
import json
import math
from pathlib import Path
import tempfile
import sys

HERE=Path(__file__).parent
PREVIOUS=HERE.parent/"BKL046-F656N-NGC1850-bias-stesso-readout-20261205"
PINS={
    "source":"a1dff82ae2db399ee7b835fe7474bc67e7894c5042020bda953832748db2552f",
    "baseline":"25f407b73b2e7be01a423d1f11af1721df0bf22148654bb0de15a52a553ce777",
    "coefficients":"6ad28b4b1c24523e5d8ec0ea8371ba22d5ad11e17cc7172b4768d00f2750c2e8",
}


def pinned(path,name):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=PINS[name]:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main():
    runtime,out=sys.argv[1:]
    table=pinned(HERE/"2024_FLT_coefficients.txt","coefficients").decode("ascii").splitlines()
    values={}
    for line in table:
        cols=line.split()
        if cols and cols[0].startswith("C"):
            key=tuple(map(int,cols[0][1:]))
            if len(cols)!=12 or key in values:
                raise ValueError("Coefficient layout differs")
            values[key]=list(map(float,cols[1:]))
    if set(values)!={(i,j) for i in range(3) for j in range(3)}:
        raise ValueError("Incomplete polynomial")
    if values[0,0][1]!=.859 or values[0,0][2]!=-.103:
        raise ValueError("Background columns differ")

    source=PREVIOUS/"verifica-readout.py"
    raw=pinned(source,"source").decode()
    expected=pinned(PREVIOUS/"riscontro.json","baseline")
    rows=[]
    def capture(local):
        value=local["earlier"][local["sid"]][3]
        exp=local["target_date"]
        electrons=value["rate"]*155.
        y=local["origin"][1]+value["xy"][1]+1.
        if not 0<y<=2051 or not 250<=electrons<=32000:
            raise ValueError("Aperture outside modeled sensitivity range")
        d=exp-55400.
        f=math.log10(electrons)
        def delta(column):
            return sum(values[i,j][column]*d**i*f**j for i,j in values)*y/2051.
        first,second=delta(1),delta(2)
        rows.append(dict(apertureElectronsPam=electrons,parallelTransfers=y,estimatedBackgroundFold1=local["k1"],
                         estimatedBackgroundFold2=local["k2"],deltaMagIf1To3=first,deltaMagIf7To10=second,
                         fluxAdjustmentPctIf1To3=100*(10**(.4*first)-1),
                         fluxAdjustmentPctIf7To10=100*(10**(.4*second)-1)))
    old="        rows.append(dict(firstFoldElectronsPerPixel="
    if raw.count(old)!=1:
        raise ValueError("Aperture observation anchor differs")
    changed=raw.replace(old,"        capture(locals())\n"+old,1)
    with tempfile.TemporaryDirectory(prefix="DSG-cte-sensitivity-") as work:
        baseline=Path(work)/"recomputed.json"
        sys.argv=[str(source),runtime,str(baseline)]
        exec(compile(changed,str(source),"exec"),
             dict(__file__=str(source),__name__="__main__",capture=capture))
        if baseline.read_bytes()!=expected:
            raise ValueError("Recomputed background diagnostic differs")
    if len(rows)!=23:
        raise ValueError("Paired source scope differs")
    def summary(key):
        xs=sorted(r[key] for r in rows)
        return dict(minimum=xs[0],median=xs[len(xs)//2],maximum=xs[-1])
    fold_counts=[sum(1<=r[key]<=3 for r in rows) for key in ("estimatedBackgroundFold1","estimatedBackgroundFold2")]
    sample=dict(schema="BKL046_NGC1850_F656N_EMPIRICAL_CTE_COEFFICIENT_SENSITIVITY_V1",pins=PINS,
                stars=len(rows),calibrationFilter="F502N",exposureFilter="F656N",
                countInOneToThreePerFold=fold_counts,backgroundBinsCompared=[[1,3],[7,10]],
                fluxAdjustmentPctIf1To3=summary("fluxAdjustmentPctIf1To3"),
                fluxAdjustmentPctIf7To10=summary("fluxAdjustmentPctIf7To10"),
                maxScenarioDeltaMagnitude=max(abs(r["deltaMagIf1To3"]-r["deltaMagIf7To10"]) for r in rows),
                rows=rows,extrapolationAcrossFilterTestedForSensitivity=True,
                correctionAdopted=False,scientificClosures=0)
    with Path(out).open("x",encoding="utf-8",newline="\n") as result:
        json.dump(sample,result,indent=2,sort_keys=True,allow_nan=False)
        result.write("\n")
    print(json.dumps({key:v for key,v in sample.items() if key!="rows"}),flush=True)


if __name__=="__main__":
    main()