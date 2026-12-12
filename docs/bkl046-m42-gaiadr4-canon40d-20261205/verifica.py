"""Project archived Gaia XP spectra through a published Canon 40D response."""
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent.parent
PINS={
    "jiang":"32a2700478d4f2b61d7018efebb399ad4f89a152f64a46831b58c1e44c2a8db2",
    "samples":"3d0ff5735eff4046d6002d3a1ce877a1cd69b775ad33cb9f7c0d68a6b181a673",
    "cross":"8a4170570cb1327f74412d51dc7feddf0ef48572bfc00fd8c5580ade4e42c25d",
    "history":"5e7b233f3b70a3aa93c41af9691c063fb249d7be039dc93454c7170fcfbbd96a",
    "held":"00a1890bcb331af2510af5f1afff78e291ed6b77d7762c9400c09b2b80d6a676",
}


def pinned(path,name):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"Pin differs for {name}")
    return raw


def project(np,wavelength,flux,error,corr,response,shift):
    lo,hi=400+shift,720+shift
    grid=np.arange(400.,721.,10.)+shift
    width=np.interp(wavelength,grid,response,left=0,right=0)*2
    width[(wavelength==lo)|(wavelength==hi)]*=.5
    i,j=np.tril_indices(len(wavelength),k=-1)
    if corr.shape!=(len(flux),len(i)):
        raise ValueError("Unexpected packed GaiaXPy correlations")
    weighed=error*width
    variance=(weighed*weighed).sum(axis=1)+2*np.sum(corr*weighed[:,i]*weighed[:,j],axis=1)
    integral=flux@width
    if np.any(variance<0) or np.any(integral<=0):
        raise ValueError("Invalid projected flux or uncertainty")
    return integral,np.sqrt(variance)


def main():
    directory,runtime,output=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    raw=pinned(directory/"jiang-camspec.txt","jiang")
    lines=raw.decode("utf-8-sig").splitlines()
    if lines.count("Canon 40D")!=1:
        raise ValueError("Camera response is ambiguous")
    row=lines.index("Canon 40D")
    green=np.asarray([float(x) for x in lines[row+2].split()])
    if green.shape!=(33,) or not np.isfinite(green).all() or np.any(green<0):
        raise ValueError("Unexpected response points")
    with np.load(BytesIO(pinned(ROOT/"BKL046-M42-GaiaDR4-XP-calibrati-20261205/campioni.npz","samples"))) as spectrum:
        ids=[str(i) for i in spectrum["sourceId"]]
        wavelength,flux,error,corr=(spectrum[k] for k in ("wavelengthNm","flux","fluxError","correlation"))
    matches=list(csv.DictReader(StringIO(pinned(ROOT/"BKL046-M42-GaiaDR4-ponte-fotometria-20261205/dr4-crossmatch.csv","cross").decode())))
    to_dr4={r["dr3_source_id"]:r["source_id"] for r in matches if r["probable_match"]=="true"}
    history=list(csv.DictReader(StringIO(pinned(ROOT/"BKL046-M42-GaiaXP-verdi-20261205/gaia-xp.csv","history").decode())))
    variables={r["source_id"] for r in history if r["phot_variable_flag"]=="VARIABLE"}
    cohort=json.loads(pinned(ROOT/"BKL046-CFA-M42-originali-controllo-20261204/dettaglio-fotometria-gaia.json","held"))
    if len(set(to_dr4.values()))!=44 or set(ids)!=set(to_dr4.values()) or set(to_dr4)!=set(cohort["sourceIds"]):
        raise ValueError("Catalog mapping differs")
    positions=np.asarray([ids.index(to_dr4[s]) for s in cohort["sourceIds"]])
    measured=np.asarray(cohort["fluxNativeADU"],dtype=float)
    counts=np.median(measured[:,:,1,1,:].mean(axis=-1),axis=1)
    if np.any(counts<=0):
        raise ValueError("Nonpositive measured aperture flux")
    usable=np.asarray([s not in variables for s in cohort["sourceIds"]])
    train=np.asarray(cohort["trainingMask"],dtype=bool)
    test=usable&~train
    results={}
    nominal=None
    for shift in (0,-10,10):
        integral,err=project(np,wavelength,flux,error,corr,green,shift)
        logratio=2.5*np.log10(integral[positions]/counts)
        offset=np.median(logratio[train&usable])
        residual=(logratio-offset)[test]
        if nominal is None:
            nominal=residual
        frac=err[positions][test]/integral[positions][test]
        results[str(shift)]={"p90AbsResidualMag":float(np.quantile(np.abs(residual),.9)),
                             "medianAbsResidualMag":float(np.median(np.abs(residual))),
                             "maxChangeFromNominalMag":float(np.max(np.abs(residual-nominal))),
                             "p90GaiaRandomErrorMag":float(np.quantile(frac*2.5/np.log(10),.9))}
    result={"cohortSize":len(counts),"training":int(np.sum(train&usable)),"holdout":int(test.sum()),
            "excludedPublishedDr3Variables":len(variables),"curveLength":len(green),"curveType":"published 40D radiance response",
            "resultsByAssumedBandShiftNm":results,"inputPins":PINS,
            "originalCameraAndOpticalResponseVerified":False,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=out)


if __name__=="__main__":
    main()