"""Compare fixed H-alpha and OH templates against measured A826 cube residuals."""
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
import tempfile

root,work,runtime,scipy,output=map(Path,sys.argv[1:])


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def replay(directory,name,script_pin,args,report,report_pin):
    source=directory/name
    if digest(source)!=script_pin:
        raise ValueError(f"{name}: published script differs")
    original=sys.argv
    try:
        sys.argv=[str(source),*[str(arg) for arg in args]]
        state=runpy.run_path(str(source))
    finally:
        sys.argv=original
    if digest(report)!=report_pin:
        raise ValueError(f"{name}: replay of published report differs")
    return state


with tempfile.TemporaryDirectory(prefix="A826-ha-oh-replay-",dir=work) as temporary:
    tmp=Path(temporary)
    niidir=root/"BKL046-30Dor-A826-NII-controllo-20261205"
    nii=replay(niidir,"verifica-controllo-nii.py",
               "2e0e263e6fa88b49505ee9788c5c7d8fd3ee506507c0f38f41e49ed7c9d6cd9e",
               [root,niidir,runtime,scipy,tmp/"nii.json"],tmp/"nii.json",
               "c3771a27ca556ec03662a2ec131d2d6e2c8fb11eb0ae840a272cee47a0b1c40e")
    lsf=replay(root/"BKL046-30Dor-A826-miscela-Ha-OH-20261205","verifica-miscela-ha-oh.py",
               "baf2f1e13d61aff3d97595a0d6e3baf2ffc8ed45cd3c9edfba8aad0272f15087",
               [root,runtime,scipy,tmp/"lsf.json"],tmp/"lsf.json",
               "35c2566f7691f836114207aa7e06217179257abb2194d2c627380286314f4a6f")

np=lsf["np"]
wave=lsf["all_channels"]
center=wave[5]
fits_data=nii["fits_data"]
response=lsf["lsf_profile"]
wave_sky=lsf["wl"]
sky_weights=lsf["strengths"]
intrinsic_nodes=lsf["ns"]
intrinsic_weights=lsf["weights"]

ha_shapes={}
for sigma in (0.,.25,.5,.75):
    if sigma:
        profile=sum(weight*response(wave,lsf["ha"]+np.sqrt(2)*sigma*node)
                    for node,weight in zip(intrinsic_nodes,intrinsic_weights))/np.sqrt(np.pi)
    else:
        profile=response(wave,lsf["ha"])
    ha_shapes[sigma]=np.mean(profile,axis=0)
oh_shapes={}
for shift in (-lsf["oh_shift"],0.,lsf["oh_shift"]):
    profile=sum(weight*response(wave,line+shift) for line,weight in zip(wave_sky,sky_weights))
    oh_shapes[shift]=np.mean(profile,axis=0)

background=np.column_stack((np.ones(len(wave)),wave-center))
central=np.arange(3,8)
models=("affine","ha","oh","joint")


def diagnostics(signal,template):
    coef,_,rank,_=np.linalg.lstsq(template,signal,rcond=None)
    if rank!=template.shape[1]:
        raise ValueError("Degenerate fitting basis")
    full=template@coef
    prediction=np.empty_like(signal)
    for row in range(len(signal)):
        kept=np.arange(len(signal))!=row
        fitted,_,rank,_=np.linalg.lstsq(template[kept],signal[kept],rcond=None)
        if rank!=template.shape[1]:
            raise ValueError("Held-out fit basis loses rank")
        prediction[row]=template[row]@fitted
    residual=prediction-signal
    return {"rmsFit":float(np.sqrt(np.mean((full-signal)**2))),
            "rmsHeldOut":float(np.sqrt(np.mean(residual**2))),
            "rmsHeldOutCore":float(np.sqrt(np.mean(residual[central]**2))),
            "signedAmplitudes":coef[2:].tolist(),"heldOutPrediction":prediction.tolist()}


def model_group(signal,hs,os):
    matrices=(background,np.column_stack((background,hs)),np.column_stack((background,os)),
              np.column_stack((background,hs,os)))
    return {name:diagnostics(signal,matrix) for name,matrix in zip(models,matrices,strict=True)}


def spectral_values(mode,region):
    valid=np.logical_and.reduce([row[1][mode][1].all(axis=0) for row in fits_data.values()])&region
    if not valid.any():
        raise ValueError("No matching spatial support")
    records={}
    for label,(wavelength,by_mode) in fits_data.items():
        spectrum=np.median(by_mode[mode][0][:,valid],axis=1)
        ix=np.argmin(abs(wavelength[:,None]-wave[None,:]),axis=0)
        if np.max(abs(wavelength[ix]-wave))>1e-8:
            raise ValueError("Historical spectra do not share the fit wavelengths")
        side=((abs(wavelength-center)>=8.)&(abs(wavelength-center)<=11.))
        if side.sum()<4:
            raise ValueError("Sideband scale lacks coverage")
        records[label]=(spectrum[ix],spectrum[side])
    return int(valid.sum()),records


results={}
for mode in ("nearest","bilinear"):
    for region,mask in nii["regions"].items():
        count,data=spectral_values(mode,mask)
        section={"validSpatialPixels":count,"pairs":{}}
        results[f"{mode}/{region}"]=section
        for test,reference in (("A826","A785"),("A826","A818"),("A785","A818")):
            goal,side=data[test]
            ref,ref_side=data[reference]
            scale=float(side@ref_side/(ref_side@ref_side))
            if not np.isfinite(scale) or not .5<=scale<=2:
                raise ValueError(f"{test}/{reference}: sideband scale outside expected range")
            for mode_scale,factor in (("equal",1.),("sidebands",scale)):
                signal=goal-factor*ref
                experiments=[]
                for width,ha_shape in ha_shapes.items():
                    for shift,oh_shape in oh_shapes.items():
                        experiments.append({"haSigmaA":width,"ohShiftA":shift,
                                            "fits":model_group(signal,ha_shape,oh_shape)})
                row={"scale":factor,"observedDifference":signal.tolist(),"cases":experiments}
                section["pairs"][f"{test}-{reference}/{mode_scale}"]=row

# The same design must recover model-generated amplitudes without any observations.
hs=ha_shapes[.5]
os=oh_shapes[0.]
fixture=model_group(3.+.15*(wave-center)+4.*hs-2.*os,hs,os)
if (not np.allclose(fixture["joint"]["signedAmplitudes"],[4,-2],rtol=0,atol=1e-9)
    or fixture["joint"]["rmsHeldOut"]>1e-9):
    raise ValueError("Synthetic joint-fit control differs")
report={"scope":"descriptive prediction across the A826 published residual channels",
        "wavelengthAngstrom":wave.tolist(),"results":results,
        "templateConstruction":"equal mean across 1152 calibrated slice LSFs",
        "syntheticControl":fixture["joint"],"fullScienceFitPerformed":False,
        "scientificEquivalenceVerified":False}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps({"apertures":len(results),"templateVariants":len(ha_shapes)*len(oh_shapes)}))