"""Repeat the frozen M42 Gaia comparison using each native green phase separately."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).parent.parent
DATA=ROOT/"BKL046-CFA-M42-originali-controllo-20261204"/"dettaglio-fotometria-gaia.json"
MODEL=ROOT/"BKL046-M42-GaiaDR4-Canon40D-Square-20261205"/"verifica.py"
PINS={
    "flux":"00a1890bcb331af2510af5f1afff78e291ed6b77d7762c9400c09b2b80d6a676",
    "model":"b656ed269e5bebe21f9c989808ac27d138c9b83199b633b4290bc2e14d6634ce",
}
TARGET="3209571889994878336"


def pinned(path,name):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=PINS[name]:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main():
    runtime,out=sys.argv[1:]
    sys.path.insert(0,runtime)
    import numpy as np

    pinned(MODEL,"model")
    predicted,_,eligible=runpy.run_path(str(MODEL))["reference"](np)
    evidence=json.loads(pinned(DATA,"flux"))
    x=np.asarray(evidence["fluxNativeADU"])
    if evidence["axes"]!=["source","frame","rawOrDark","radius","greenPhase"] or x.shape!=(44,16,2,3,2):
        raise ValueError("Frozen cohort layout differs")
    t=evidence["sourceIds"].index(TARGET)
    training=np.asarray(evidence["trainingMask"],dtype=bool)
    fit=training&eligible
    held=~training&eligible
    if fit.sum()!=16 or held.sum()!=21 or not held[t]:
        raise ValueError("Training or held assignments differ")
    report=[]
    for i,radius in enumerate((5,7,9)):
        sample=x[:,:,1,i,:]
        native=np.median(sample,axis=1)
        if not (np.isfinite(native).all() and (native>0).all()):
            raise ValueError("Non-positive paired flux")
        pooled=2.5*np.log10(predicted/np.median(sample.mean(axis=-1),axis=1))
        pooled-=np.median(pooled[fit])
        v=2.5*np.log10(predicted[:,None]/native)
        v-=np.median(v[fit],axis=0)
        if radius==7 and not np.isclose(pooled[t],1.3150720528447621,rtol=0,atol=1e-12):
            raise ValueError("Frozen pooled residual did not reproduce")
        phase=v[:,0]-v[:,1]
        frame_phase=2.5*np.log10(sample[t,:,1]/sample[t,:,0])
        report.append(dict(radiusSensorPixels=radius,targetPooledResidualMag=float(pooled[t]),
                           targetPhaseResidualMag=v[t].tolist(),targetPhaseDifferenceMag=float(phase[t]),
                           heldPhaseDifferenceP90AbsMag=float(np.quantile(np.abs(phase[held]),.9)),
                           p90AbsHeldByPhaseMag=np.quantile(np.abs(v[held]),.9,axis=0).tolist(),
                           targetFramePhaseDifferenceMinMaxMag=[float(frame_phase.min()),float(frame_phase.max())]))
    record=dict(schema="BKL046_M42_GAIA_CFA_NATIVE_GREEN_PHASE_RESIDUAL_V1",pins=PINS,
                targetDr3SourceId=TARGET,phaseParity=["even y / odd x","odd y / even x"],
                trainingStars=int(fit.sum()),heldStars=int(held.sum()),frames=x.shape[1],results=report,
                detectorLinearityEstablished=False,scientificClosures=0)
    with Path(out).open("x",encoding="utf-8",newline="\n") as result:
        json.dump(record,result,sort_keys=True,indent=2,allow_nan=False)
        result.write("\n")
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    main()