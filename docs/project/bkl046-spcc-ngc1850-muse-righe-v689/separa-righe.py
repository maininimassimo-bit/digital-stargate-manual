"""Decompose relative MUSE colour changes into line-window and continuum terms."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

TARGET="4661271076597871488"
MEASURE="0232187b6f652fa19c73e88caa0cb469304a988f1333a3d24fb3592aba3a6914"
TARGET_REPORT="52d504c9a1c62c1d271004a34ae4ceecf91e4ac6084a266b7161a84883eb3e2d"
CONTROL_REPORT="07e0cf96dcbd61c24fb56b688d794f39bcb1fbc33f5467348e95b16e447a1ac4"
CUTS="f2e70e36cc92dc918c8f61c019bb69bb96510f769e0e65a8a96f3cf000acaf75"
SELECT="7ad7c3aa2587f9ab6ac4a2fe071d3f9919726d62086320259bb5204275674c8c"
EPOCHS="ff505c442b5981c9362d8218764c3b2a662edfbcb20acf4e8aa56160ca4de6cc"
WINDOWS={
    "narrow":{"F656N":(6562,6575),"F673N":(6719,6742)},
    "wide":{"F656N":(6548,6593),"F673N":(6714,6748)},
}
SIDEBANDS={"F656N":((6526,6545),(6596,6615)),"F673N":((6689,6710),(6752,6773))}


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def smooth_lines(air,flux,band,windows):
    if band not in windows:
        return flux
    line=(air>=windows[band][0])&(air<=windows[band][1])
    left,right=SIDEBANDS[band]
    wing=((air>=left[0])&(air<=left[1]))|((air>=right[0])&(air<=right[1]))
    if (line.sum()<8 or wing.sum()<20 or not np.isfinite(flux[line|wing]).all()):
        raise ValueError(f"Invalid local continuum around {band}")
    origin=float(np.mean(air[line]))
    fit=np.polynomial.polynomial.polyfit(air[wing]-origin,flux[wing],1)
    continuum=np.polynomial.polynomial.polyval(air[line]-origin,fit)
    if (continuum<=0).any():
        raise ValueError(f"Non-positive local continuum around {band}")
    altered=flux.copy()
    altered[line]=continuum
    return altered


def gather(root,measure,psf,base,bands,previous_controls):
    controls=root/"BKL046-SPCC-NGC1850-MUSE-controlli-v688"
    visits=root/"BKL046-SPCC-NGC1850-MUSE-epoche-v686"
    target=json.loads(checked(visits/"ritagli.json",CUTS))
    reg=json.loads(checked(visits/"riscontro.json",EPOCHS))
    selection=json.loads(checked(controls/"controlli.json",SELECT))
    inputs=[]
    for i,epoch in enumerate(selection["epochs"]):
        product=epoch["product"]
        visit,=[v for v in reg["products"] if v["product"]==product and v["registrationQualified"]]
        diag,=[s for s in visit["diagnostic"]["targetDiagnostic"] if s["sourceId"]==TARGET and s["coveredAndMatched"]]
        cut,=[entry for entry in target if entry["product"]==product and entry["sourceId"]==TARGET]
        inputs.append((visits,cut,diag["cutoutCenterWorld"]))
        path=controls/f"ritagli-{i}.json"
        cuts=json.loads(checked(path,previous_controls["manifestsSha256"][path.name]))
        for source in epoch["centers"]:
            cut,=[x for x in cuts if x["product"]==product and x["sourceId"]==source["sourceId"]]
            inputs.append((controls,cut,source["center"]))
    out={}
    for folder,cut,center in inputs:
        sid=cut["sourceId"]
        path=folder/cut["name"]
        if path.stat().st_size!=cut["bytes"]:
            raise ValueError(f"Size mismatch: {path.name}")
        samples=[]
        names={id(wave):band for band,(wave,_) in bands.items()}
        def pinned(path_arg,key):
            if path_arg!=path or key!=sid:
                raise ValueError("Unexpected input")
            return checked(path_arg,cut["sha256"])
        def synthetic(air,flux,tw,tr):
            band=names[id(tw)]
            use=base["synthetic"]
            full,cover=use(air,flux,tw,tr)
            replaced={key:use(air,smooth_lines(air,flux,band,w),tw,tr)[0] for key,w in WINDOWS.items()}
            if full<=0 or min(replaced.values())<=0:
                raise ValueError(f"Non-positive count: {band}")
            samples.append((band,dict(full=full,replaced=replaced)))
            return full,cover
        trials=psf["extract"]({**base,"pinned":pinned,"synthetic":synthetic},path,sid,center,bands)
        if len(samples)!=len(trials)*len(bands) or not all(t["eligible"] for t in trials.values()):
            raise ValueError(f"Unqualified source: {sid}")
        out.setdefault(cut["product"],{})[sid]={
            model:dict(samples[i*len(bands):(i+1)*len(bands)]) for i,model in enumerate(trials)
        }
    return out


def decompose(a,b,window):
    def log_epoch(record,band):
        early,late=a[band],b[band]
        return float(np.log(early[record]/late[record]))
    def log_line(band):
        early,late=a[band],b[band]
        return float(np.log(early["full"]/early["replaced"][window])
                     -np.log(late["full"]/late["replaced"][window]))
    red=log_epoch("full","F673N")
    ha=log_epoch("full","F656N")
    sii_line=log_line("F673N")
    ha_line=-log_line("F656N")
    return np.array([red-ha,red-ha-sii_line-ha_line,sii_line,ha_line])


def breakdown(spectra,reference):
    result={}
    labels=("total","continuum","siiWindow","hAlphaWindow")
    for product,stars in spectra.items():
        if product==reference:
            continue
        data={}
        for win in WINDOWS:
            models={}
            for model in stars[TARGET]:
                diffs={sid:decompose(source[model],spectra[reference][sid][model],win)
                       for sid,source in stars.items()}
                target=diffs.pop(TARGET)
                controls=np.stack(list(diffs.values()))
                normalized=target-np.mean(controls,axis=0)
                if abs(normalized[0]-normalized[1:].sum())>1e-12:
                    raise ValueError("Inconsistent line decomposition")
                models[model]=dict(
                    targetLog=dict(zip(labels,target.tolist(),strict=True)),
                    controlsLog={sid:dict(zip(labels,vals.tolist(),strict=True)) for sid,vals in diffs.items()},
                    differentialLog=dict(zip(labels,normalized.tolist(),strict=True)),
                    differentialFraction=dict(zip(labels,np.expm1(normalized).tolist(),strict=True)))
            data[win]=models
        result[product]=data
    return result


def verify_totals(spectra,target,controls):
    for product,stars in spectra.items():
        for sid,models in stars.items():
            previous=(target["models"][product][sid] if sid==TARGET else controls["stars"][product][sid])
            for model,bands in models.items():
                for band,entry in bands.items():
                    if not np.isclose(entry["full"],previous[model]["filters"][band]["counts"],rtol=1e-12,atol=0):
                        raise ValueError(f"Baseline photometry disagrees: {product} {sid} {model} {band}")


def main(root):
    measure_root=root/"BKL046-SPCC-NGC1850-MUSE-colori-epoca-v687"
    control_root=root/"BKL046-SPCC-NGC1850-MUSE-controlli-v688"
    measure=dict(__name__="visits",np=np,fits=fits,WCS=WCS,least_squares=least_squares)
    exec(compile(checked(measure_root/"misura.py",MEASURE),"v687/misura.py","exec"),measure)
    psf,base=measure["modules"](root,root/"BKL046-SPCC-NGC1850-MUSE-PSF-v685")
    bands={k:tuple(v) for k,v in measure["passbands"](root,base).items()}
    controls=json.loads(checked(control_root/"riscontro.json",CONTROL_REPORT))
    target=json.loads(checked(measure_root/"riscontro.json",TARGET_REPORT))
    spectra=gather(root,measure,psf,base,bands,controls)
    verify_totals(spectra,target,controls)
    print(json.dumps(dict(schema="BKL046-MUSE-line-windows-v689",star=TARGET,reference=target["pairVisit"],
                          windowsAirAngstrom=WINDOWS,sidebandsAirAngstrom=SIDEBANDS,
                          rawFluxCounts=spectra,decomposition=breakdown(spectra,target["pairVisit"]),
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.optimize import least_squares
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
