import csv
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

import numpy as np


def main(work,dap_csv,out):
    helper=runpy.run_path(str(work/"misura.py"))
    fixed=runpy.run_path(str(work/"confronta-dap.py"))["keyed"]
    with dap_csv.open(newline="") as stream:
        dap=fixed(list(csv.DictReader(stream)),False)
    with (work/"diretto.csv").open(newline="") as stream:
        fixed_rows=fixed(list(csv.DictReader(stream)),True)
    with np.load(work/"diretto.npz",allow_pickle=False) as data:
        wave=data["wave"]
        all_flux,all_error,all_mask=(data[k] for k in ("flux","ivar","mask"))
        ids=data["fiber"]
        lines=helper["LINES"]
        ha=lines["ha"]
        offsets=wave-ha
        core=np.abs(offsets)<=3
        side=(np.abs(offsets)>=4.5)&(np.abs(offsets)<=7.5)
        ids_kept=[]
        changes=[]
        for i,k in enumerate(ids):
            k=int(k)
            if (k,"6563") not in dap:
                continue
            flux,ivar,mask=all_flux[i],all_error[i],all_mask[i]
            valid=np.isfinite(flux)&np.isfinite(ivar)&(ivar>0)&(mask==0)
            if not valid[core|side].all():
                continue
            A=np.column_stack((np.ones(int(side.sum())),offsets[side]))
            fit=np.linalg.lstsq(A*np.sqrt(ivar[side,None]),flux[side]*np.sqrt(ivar[side]),rcond=None)[0]
            line=np.maximum(flux[core]-(fit[0]+fit[1]*offsets[core]),0)
            if not line.sum()>0:
                continue
            shift=float(offsets[core]@line/line.sum())
            if abs(shift)>2:
                continue
            measured={k:helper["local"](wave,flux,ivar,mask,v*(1+shift/ha),2.5) for k,v in lines.items()}
            fixed_m=[fixed_rows[k,line] for line in ("ha","nii6583","nii6548")]
            dap_m=[dap[k,line] for line in ("6563","6583","6548")]
            if not all(m is not None and m["snrDiagonal"]>=10 for m in measured.values()):
                continue
            if not all(row["snrDiagonal"] and float(row["snrDiagonal"])>=10 for row in fixed_m):
                continue
            if not all(row["fluxPM"] and row["errorPM"] and float(row["errorPM"])>0
                and float(row["fluxPM"])>=10*float(row["errorPM"]) for row in dap_m):
                continue
            ref=float(dap_m[1]["fluxPM"])/float(dap_m[0]["fluxPM"])
            before=float(fixed_m[1]["flux"])/float(fixed_m[0]["flux"])
            after=measured["nii6583"]["flux"]/measured["ha"]["flux"]
            changes.append((shift,ref,before,after,before-ref,after-ref))
            ids_kept.append(k)
    a=np.asarray(changes)
    assert a.ndim==2 and a.shape[0]>100
    digest={}
    for path in (work/"diretto.npz",work/"diretto.csv",dap_csv):
        with path.open("rb") as stream:
            digest[path.name]=file_digest(stream,"sha256").hexdigest()
    report=dict(schema="BKL046_M20_LVM_RECENTER_FIBER_SENSITIVITY_V1",sourceSha256=digest,commonFibers=len(a),
                orderedFiberIds=ids_kept,values=dict(zip(
                    ("haShiftAngstrom","dapRatio","fixedRatio","recenteredRatio","fixedMinusDap","recenteredMinusDap"),
                    np.quantile(a,[.1,.5,.9],axis=0).T.tolist(),strict=True)),
                absDisagreementDecreased=int((np.abs(a[:,5])<np.abs(a[:,4])).sum()),
                sameExposure=True,independentAstrophysicalValidation=False,
                absoluteFluxTransferQualified=False,nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
