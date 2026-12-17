"""Measure R/G/B on the same CCD-plane apertures and Gaia reference targets."""
from hashlib import sha256
from pathlib import Path
from io import BytesIO, StringIO
import csv
import json
import runpy
import sys
import zipfile

HERE=Path(__file__).parent
ROOT=HERE.parent
DATA=ROOT/"BKL046-CFA-M42-originali-controllo-20261204"
GREEN=DATA/"verifica-fotometria-gaia.py"
PROJECTION=ROOT/"BKL046-M42-GaiaDR4-Canon40D-20261205"/"verifica.py"
PINS={
    "photometry":"066f8c90a6941498bc1d050abda5047435f4a1cbb4da3cc4c375fc298960d110",
    "greenFlux":"00a1890bcb331af2510af5f1afff78e291ed6b77d7762c9400c09b2b80d6a676",
    "model":"086a6d856519b11ca6ccd15943bbf53505da812abb8c60f3dd464d4f4cb2ddf7",
    "wheel":"fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562",
}
TARGET="3209571889994878336"


def pinned(path,name):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=PINS[name]:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main():
    dependencies,vc,output=sys.argv[1:]
    wheel=HERE/"rawpy-0.25.1-cp312-cp312-win_amd64.whl"
    pinned(wheel,"wheel")
    distribution=HERE/"rawpy-wheel"
    with zipfile.ZipFile(wheel) as package:
        members=[n for n in package.namelist() if n.startswith("rawpy/") and not n.endswith("/")]
        for n in members:
            leaf=distribution/n
            leaf.parent.mkdir(parents=True,exist_ok=True)
            data=package.read(n)
            if leaf.exists():
                if leaf.read_bytes()!=data:
                    raise ValueError("Decoder unpack differs")
            else:
                leaf.write_bytes(data)
    green=pinned(GREEN,"photometry").decode()
    sys.argv=[str(GREEN),str(DATA),str(HERE),dependencies,vc]
    globals_={"__name__":"fixed_cfa_reader"}
    exec(compile(green[:green.index("def cut(")],str(GREEN),"exec"),globals_)
    np=globals_["np"]
    for key in ("manifest","gaia","protocol"):
        if key not in globals_:
            raise ValueError("Missing photometry input")
    load=globals_["load"]
    master=np.median(np.stack([load(row)[0] for row in globals_["darks"]],axis=0),axis=0).astype(np.float32)
    evidence=json.loads(pinned(DATA/"dettaglio-fotometria-gaia.json","greenFlux"))
    original=np.asarray(evidence["fluxNativeADU"])
    census=evidence["sourceIds"]
    train=np.asarray(evidence["trainingMask"],dtype=bool)
    t=census.index(TARGET)
    frames=globals_["gaia"]["results"]
    if [r["name"] for r in frames]!=evidence["frames"]:
        raise ValueError("Frame order differs")
    k=len(census)
    measured=np.full((k,len(frames),4),np.nan)
    snr=np.full_like(measured,np.nan)
    saturates=np.zeros((k,len(frames),4),dtype=bool)
    phases=((0,0),(0,1),(1,0),(1,1))
    low,high=globals_["protocol"]["skyAnnulusSensorPixels"]
    for frame_index,frame in enumerate(frames):
        source=globals_["exposure"][frame["name"]]
        image,white=load(source)
        m={p["sourceId"]:p for p in frame["matches"]}
        for j,sid in enumerate(census):
            wx,wy=2*np.asarray(m[sid]["xyGreen"])+.5
            x0,x1=int(np.floor(wx-high)),int(np.ceil(wx+high))+1
            y0,y1=int(np.floor(wy-high)),int(np.ceil(wy+high))+1
            x,y=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1))
            sq=(x-wx)**2+(y-wy)**2
            raw=image[y0:y1,x0:x1].astype(float)
            pixels=raw-master[y0:y1,x0:x1]
            for p,(py,px) in enumerate(phases):
                site=(y%2==py)&(x%2==px)
                sky=pixels[site&(sq>=low**2)&(sq<=high**2)]
                cut=site & (sq<=49)
                if len(sky)<35:
                    continue
                center=np.median(sky)
                total=float(np.sum(pixels[cut]-center))
                sigma=max(1.,1.4826*np.median(np.abs(sky-center)))
                measured[j,frame_index,p]=total
                snr[j,frame_index,p]=total/(sigma*np.sqrt(cut.sum()))
                saturates[j,frame_index,p]=(raw[cut]>=white-16).any()
    if not np.allclose(measured[:,:,1:3],original[:,:,1,1,:],rtol=0,atol=0):
        raise ValueError("Original aperture flux did not reproduce on both green phases")

    pinned(PROJECTION,"model")
    projection=runpy.run_path(str(PROJECTION))
    read=projection["pinned"]
    ref=read(PROJECTION.parent/"jiang-camspec.txt","jiang").decode("utf-8-sig").splitlines()
    start=ref.index("Canon 40D")
    rgb=np.array([[float(x) for x in ref[start+i].split()] for i in (1,2,3)])
    if rgb.shape!=(3,33) or np.any(rgb<0):
        raise ValueError("Response grid differs")
    with np.load(BytesIO(read(ROOT/"BKL046-M42-GaiaDR4-XP-calibrati-20261205/campioni.npz","samples"))) as spectrum:
        keys=[str(i) for i in spectrum["sourceId"]]
        wave,flux=spectrum["wavelengthNm"],spectrum["flux"]
    cross=list(csv.DictReader(StringIO(read(ROOT/"BKL046-M42-GaiaDR4-ponte-fotometria-20261205/dr4-crossmatch.csv","cross").decode())))
    mapper={r["dr3_source_id"]:r["source_id"] for r in cross if r["probable_match"]=="true"}
    history=list(csv.DictReader(StringIO(read(ROOT/"BKL046-M42-GaiaXP-verdi-20261205/gaia-xp.csv","history").decode())))
    variables={r["source_id"] for r in history if r["phot_variable_flag"]=="VARIABLE"}
    indices=[keys.index(mapper[sid]) for sid in census]
    weights=np.array([np.interp(wave,np.arange(400.,721.,10.),r,left=0,right=0)*2 for r in rgb])
    weights[:,(wave==400)|(wave==720)]*=.5
    pred=flux[indices]@weights.T

    accepted=(snr>=globals_["protocol"]["minPhaseApertureSNRProxy"])&~saturates
    supported=np.all(accepted,axis=(1,2))&np.asarray([sid not in variables for sid in census])
    fit,held=supported&train,supported&~train
    if fit.sum()<10 or held.sum()<10 or not held[t] or not np.all(pred>0):
        raise ValueError("Insufficient common usable RGB sample")
    rgb_adu=measured[:,:,[0,1,3]].copy()
    rgb_adu[:,:,1]=measured[:,:,1:3].mean(axis=-1)
    rel=2.5*np.log10(pred[supported]/np.median(rgb_adu[supported],axis=1))
    residual=rel-np.median(rel[train[supported]],axis=0)
    target=residual[list(np.flatnonzero(supported)).index(t)]
    report=dict(schema="BKL046_M42_GAIA_CFA_NATIVE_RGB_RESIDUAL_V1",pins=PINS,
                targetDr3SourceId=TARGET,trainingCommon=int(fit.sum()),heldCommon=int(held.sum()),
                frames=len(frames),apertureRadiusSensorPx=7,channels=["R","G","B"],
                targetResidualMag=target.tolist(),targetRMinusG=float(target[0]-target[1]),
                targetBMinusG=float(target[2]-target[1]),
                p90AbsHeldResidualMag=np.quantile(np.abs(residual[~train[supported]]),.9,axis=0).tolist(),
                greenFluxReproducedOnEveryOriginalSample=True,
                detectorLinearityEstablished=False,scientificClosures=0)
    with Path(output).open("x",encoding="utf-8",newline="\n") as result:
        json.dump(report,result,sort_keys=True,indent=2,allow_nan=False)
        result.write("\n")
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    main()