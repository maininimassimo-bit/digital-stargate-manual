import hashlib
import json
from pathlib import Path
import sys


TRACER="a5dfa07094830dab8a6e304a5bb832302194117914f2890e46bc7eee836ae8ab"
GEOMETRY="82d6e768aa31e64882042ca4f15b758289e4f14ff6362ac6e17de0621c5b334d"


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Different source file: {path.name}")
    return raw


def diagnostic(positions,dq,sci,pam):
    import numpy as np

    row_index={}
    for y,x in positions:
        row_index.setdefault(y,[]).append(x)
    xmin=min(x for _,x in positions)
    xmax=max(x for _,x in positions)
    result=[]
    for gap,width in ((7,8),(10,10)):
        columns=np.r_[xmin-gap-width+1:xmin-gap+1,xmax+gap:xmax+gap+width]
        if columns.min()<0 or columns.max()>=dq.shape[1]:
            raise ValueError("Background columns outside the chip")
        clean=[]
        mixed=[]
        for y,centers in row_index.items():
            side_values=sci[y,columns].astype(float)
            valid=(dq[y,columns]==0)&np.isfinite(side_values)
            if np.count_nonzero(valid[:width])<width//2 or np.count_nonzero(valid[width:])<width//2:
                break
            background=float(np.median(side_values[valid]))
            for x in centers:
                value=float((sci[y,x]-background)*pam[y,x])
                if not np.isfinite(value):
                    raise ValueError("Nonfinite recorded count")
                (clean if dq[y,x]==256 else mixed).append(value)
        else:
            good_sum=float(np.sum(clean))
            flagged_sum=float(np.sum(mixed))
            all_sum=good_sum+flagged_sum
            if all_sum<=0:
                raise ValueError("Component sum not positive")
            result.append(dict(
                flankGap=gap,flankWidth=width,rows=len(row_index),cleanPixelCount=len(clean),
                mixedPixelCount=len(mixed),only256RecordedElectrons=good_sum,mixedRecordedElectrons=flagged_sum,
                allRecordedElectrons=all_sum,mixedRecordedFraction=flagged_sum/all_sum,
                status="DIAGNOSTIC_COUNTS_ONLY",
            ))
            continue
        result.append(dict(flankGap=gap,flankWidth=width,status="BACKGROUND_COVERAGE_REFUSED",
                           measuredComponentPixels=sum(len(v) for v in (clean,mixed)),rows=len(row_index)))
    return result


def main():
    directory,archive,dependencies=map(Path,sys.argv[1:])
    prior=archive/"BKL046-GO9433-scie-chip-intero-20261203"
    loader=prior/"verifica.py"
    source=checked(loader,TRACER).decode()
    geometry=json.loads(checked(prior/"riscontro.json",GEOMETRY))
    substitutions=(
        ("def trace(flags,x,y):","def trace(flags,x,y,sci,pam):"),
        ("flagsCounts=dict(sorted(flags_summary.items())),columnCount=len({x for _,x in positions}))",
         "flagsCounts=dict(sorted(flags_summary.items())),columnCount=len({x for _,x in positions}),countDiagnostic=diagnostic(positions,flags,sci,pam))"),
        ("status[i]=trace_case(i,p2,bdq,chip)","status[i]=trace_case(i,p2,bdq,chip,b,pams[chip])"),
        ("def trace_case(i,position,dq,chip):","def trace_case(i,position,dq,chip,sci,pam):"),
        ("result=trace(dq,x,y)","result=trace(dq,x,y,sci,pam)"),
        ('BKL046_GO9433_EXTENDED_TRAIL_FULL_CHIP_DIAGNOSTIC_V1','BKL046_GO9433_EXTENDED_TRAIL_MIXED_FLAG_COUNTS_V1'),
        ("sourceSha256=SOURCE,precedingReportSha256=TRAILS,observations=observed,",
         "sourceSha256=SOURCE,precedingReportSha256=GEOMETRY,observations=observed,"),
    )
    for old,new in substitutions:
        if source.count(old)!=1:
            raise ValueError("Frozen tracer boundary differs")
        source=source.replace(old,new)
    prefix,separator,_=source.partition('    with (directory/"riscontro.json")')
    if not separator:
        raise ValueError("Frozen output boundary differs")
    namespace={"__name__":"pinned_trail_tracer","__file__":str(loader),"diagnostic":diagnostic,"GEOMETRY":GEOMETRY}
    exec(compile(prefix+"    return report\n",str(loader),"exec"),namespace)
    report=json.loads(json.dumps(namespace["main"](),allow_nan=False))
    for before,after in zip(geometry["observations"],report["observations"],strict=True):
        if any(after.get(key)!=value for key,value in before.items()):
            raise ValueError("Original detector trace did not reproduce")
    report.update(geometryReproduced=len(report["observations"]),scientificFluxInferred=False)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
