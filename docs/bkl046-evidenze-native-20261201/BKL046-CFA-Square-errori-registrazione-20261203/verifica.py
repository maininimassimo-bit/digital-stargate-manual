from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE_PIN="d39302be6b7d5a5f93d8af773c3c5d112806a80bccf7ff5fb5a8ad66dac58562"
RECEIPT_PIN="af27a7ba122a66aa04f454819e9ed9eb14e5daaaf8059b5b991fbf74d4f25b6b"


def checked(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen control differs: {Path(path).name}")
    return raw


def main():
    directory,control=map(Path,sys.argv[1:])
    scope={"__name__":"frozen_square_control"}
    source=control/"verifica.py"
    exec(compile(checked(source,SOURCE_PIN),str(source),"exec"),scope)
    prior=json.loads(checked(control/"riscontro.json",RECEIPT_PIN))
    patterns=scope["PATTERNS"]
    grid=scope["OUTPUT"]
    box=scope["box_average"]
    exact=scope["PHASES"]["fullCfaPhaseGrid"]
    signal=scope["SIGNALS"]["compact"]
    build=scope["candidate"]
    errors={
        "exact":((Q(0),Q(0)),)*4,
        **{f"common-{size}":((size,-size),)*4 for size in (Q(1,8),Q(1,4))},
        **{f"opposed-{size}":((size,size),(-size,size),(size,-size),(-size,-size))
           for size in (Q(1,8),Q(1,4))},
    }
    truth=[box(x,y,Q(1,2),signal) for x,y in grid]
    ideal_total=sum(truth)
    ideal_moment=[sum(t*p[k] for p,t in zip(grid,truth,strict=True))/ideal_total for k in (0,1)]
    aperture=[Q(7,2)<=x<=Q(9,2) and Q(3)<=y<=Q(5) for x,y in grid]
    ideal_aperture=sum(value for value,inside in zip(truth,aperture,strict=True) if inside)
    if ideal_aperture!=ideal_total:
        raise ValueError("Reference aperture does not contain the analytic signal")

    observations=[]
    for name,perturbations in errors.items():
        reconstruction=tuple((a+dx,b+dy) for (a,b),(dx,dy) in zip(exact,perturbations,strict=True))
        for width in scope["DROP"]:
            footprint=build(reconstruction,width)
            for pattern in patterns:
                for color in "RGB":
                    values=[]
                    for row in footprint:
                        selected=[(frame,i,j,area) for frame,i,j,area in row
                                  if pattern[(j%2)*2+i%2]==color]
                        norm=sum(area for _,_,_,area in selected)
                        if not norm:
                            values.append(None)
                            continue
                        value=sum(area*box(i+exact[frame][0],j+exact[frame][1],Q(1),signal)
                                  for frame,i,j,area in selected)/norm
                        values.append(value)
                    covered=sum(value is not None for value in values)
                    sub_covered=sum(value is not None and inside for value,inside in zip(values,aperture,strict=True))
                    total=sum(value for value in values if value is not None)
                    if total<=0:
                        raise ValueError("Compact control has no measured signal")
                    center=[sum(value*xy[k] for xy,value in zip(grid,values,strict=True) if value is not None)/total
                            for k in (0,1)]
                    local=sum(value for value,inside in zip(values,aperture,strict=True) if value is not None and inside)
                    supported_truth=sum(t for t,value in zip(truth,values,strict=True) if value is not None)
                    if name=="exact":
                        expected,=[r for r in prior["rows"] if r["phaseSet"]=="fullCfaPhaseGrid"
                                   and r["pixfrac"]==str(width) and r["pattern"]==pattern and r["channel"]==color
                                   and not r["missingFourthExposure"] and not r["unequalWeights"]]
                        if covered!=expected["covered"] or total/ideal_total!=Q(expected["flux"]["compact"]["exactReconstructedOnCoveredRatio"]):
                            raise ValueError("Frozen exact registration control differs")
                    observations.append(dict(error=name,pattern=pattern,channel=color,pixfrac=str(width),covered=covered,
                        coveredAperture=sub_covered,availableAperture=sum(aperture),
                        idealFluxOnCoveredFraction=float(supported_truth/ideal_total),
                        totalRecoveredFraction=float(total/ideal_total),localRecoveredFraction=float(local/ideal_aperture),
                        centroidShiftPixels=[float(v-r) for v,r in zip(center,ideal_moment,strict=True)]))
    summary=[]
    for error in errors:
        for width in map(str,scope["DROP"]):
            selected=[r for r in observations if r["error"]==error and r["pixfrac"]==width]
            summary.append(dict(error=error,pixfrac=width,conditions=len(selected),
                coveredRange=[min(r["covered"] for r in selected),max(r["covered"] for r in selected)],
                minimumLocalRecoveredFraction=min(r["localRecoveredFraction"] for r in selected),
                maximumLocalRecoveredFraction=max(r["localRecoveredFraction"] for r in selected),
                totalRecoveredRange=[min(r["totalRecoveredFraction"] for r in selected),max(r["totalRecoveredFraction"] for r in selected)],
                maxCentroidComponentShift=max(abs(v) for r in selected for v in r["centroidShiftPixels"])))
    report=dict(schema="BKL046_EXACT_SQUARE_CFA_REGISTRATION_STRESS_V1",controlSha256=RECEIPT_PIN,
                trueDitherPhases=[[str(x),str(y)] for x,y in exact],
                reconstructionOffsetErrors={name:[[str(x),str(y)] for x,y in v] for name,v in errors.items()},
                commonOutputGrid=prior["outputGrid"],errorUnits="native pixels",summary=summary,
                conditions=len(observations),rows=observations,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

