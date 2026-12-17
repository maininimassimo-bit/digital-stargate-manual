from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys


def main(source,output):
    raw=source.read_bytes()
    digest=sha256(raw).hexdigest()
    assert digest=="e88f0f8d26ce807f08c8a4635ec8c3f3b0dbf56d6587a426f3198f9c88405da4"
    report=json.loads(raw)
    groups={}
    for exposure in report["rows"]:
        for row in exposure["tests"]:
            key=exposure["field"],exposure["extentPixel"],row["sidePixel"],row["clipBrightTail"]
            groups.setdefault(key,[]).append(row)
    summaries=[]
    for (field,extent,side,clip), rows in sorted(groups.items()):
        valid=[r["spatialP90AboutMedianDn"] for r in rows if len(r["blocks"])>=4]
        holdout=list(itertools.chain.from_iterable(r.get("planeHoldout",[]) for r in rows))
        summaries.append(dict(field=field,extentPixel=extent,sidePixel=side,clipped=clip,
            distinctPhasesAndEpochs=len(rows),withFourOrMoreBlocks=len(valid),
            spatialP90RangeDn=None if not valid else [min(valid),max(valid)],
            planeFoldCount=len(holdout),
            planeImprovementCount=sum(r["fittedPlaneP90Dn"]<r["constantOnlyP90Dn"] for r in holdout)))
    out=dict(schema="BKL046_MARS_ZTF_BACKGROUND_REAL_EPOCHS_SUMMARY_V1",fullReportSha256=digest,
             nativePixInsightExecution=False,scientificClosuresAdded=0,summaries=summaries)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
