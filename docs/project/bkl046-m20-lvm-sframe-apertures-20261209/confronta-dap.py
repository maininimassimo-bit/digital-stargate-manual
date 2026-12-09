import csv
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def keyed(rows,sframe):
    result={}
    for row in rows:
        if sframe and row["halfWidthA"]!="2.5":
            continue
        key=(int(row["fiber"]),row["line"])
        assert key not in result
        result[key]=row
    return result


def q(values):
    return [float(v) for v in np.quantile(values,[.1,.5,.9])] if len(values) else None


def summary(ids, direct, dap, arm, lines, cutoff):
    ratio=[]
    ref=[]
    names={"ha":"6563","nii6548":"6548","nii6583":"6583"}
    for i in sorted(ids):
        a=[]
        b=[]
        for name in lines:
            first=direct[i,name]
            second=dap[i,names[name]]
            assert abs(float(first["raDeg"])-float(second["raDeg"]))<1e-8
            assert abs(float(first["decDeg"])-float(second["decDeg"]))<1e-8
            if not first["flux"] or not second["flux"+arm] or not second["error"+arm]:
                break
            v,ev=float(second["flux"+arm]),float(second["error"+arm])
            if float(first["snrDiagonal"])<cutoff or ev<=0 or v<cutoff*ev:
                break
            a.append(float(first["flux"]))
            b.append(v)
        if len(a)==len(lines):
            ratio.append(a[1]/a[0])
            ref.append(b[1]/b[0])
    x,y=np.asarray(ratio),np.asarray(ref)
    return dict(pairedFibers=len(x),directRatioP10P50P90=q(x),dapRatioP10P50P90=q(y),
                directMinusDapP10P50P90=q(x-y),withinTenPercentOfDirect=int((np.abs(x-y)<=np.abs(x)*.1).sum()))


def main(work,dap_csv,out):
    direct=keyed(read(work/"diretto.csv"),True)
    dap=keyed(read(dap_csv),False)
    ids={i for i,_ in direct}&{i for i,_ in dap}
    report={}
    for arm in ("NP","PM"):
        report[arm]={name:{str(snr):summary(ids,direct,dap,arm,lines,snr) for snr in (3,5,10)} for name,lines in (
            ("twoLines",("ha","nii6583")),("threeLines",("ha","nii6583","nii6548")))}
    sha={}
    for key,path in (("direct",work/"diretto.csv"),("dap",dap_csv)):
        with path.open("rb") as stream:
            sha[key]=file_digest(stream,"sha256").hexdigest()
    result=dict(schema="BKL046_M20_LVM_DIRECT_VS_DAP_V1",windowHalfAngstrom=2.5,
                measurements=report,fiberIdsJoint=len(ids),csvSha256=sha, absoluteFluxTransferQualified=False,
                nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(result,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
