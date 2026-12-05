"""Test whether a wavelength shift fitted outside the core predicts the local A826 feature."""
from hashlib import sha256
import json
from pathlib import Path
import sys

root, work, runtime, output = map(Path, sys.argv[1:])
prior = root / "BKL046-30Dor-OH-modelli-cielo-e-controlli-20261204"
source = prior / "verifica.py"
source_pin = "7c1be942c33beac45a28396200b37049827c27f36600fc25019f5ef1477f72c4"
source_bytes = source.read_bytes()
if sha256(source_bytes).hexdigest() != source_pin:
    raise ValueError("Reference extractor hash")
prefix = source_bytes.decode().split("\ndef distribution(",1)[0].replace(
    "root,work,runtime,output=map(Path,sys.argv[1:])", "root,work,runtime,output=paths")
context = {"paths": (root,prior,runtime,output)}
exec(compile(prefix,str(source),"exec"),context)
np, cubes, target, distance, wave = (context[k] for k in ("np","M","target","distance","wave_by_label"))
channel = np.arange(-10,11)
core = abs(channel)<=2
inner_domain = abs(channel)<=8
splits = {
    "near": (abs(channel)>=3)&(abs(channel)<=6),
    "outer": (abs(channel)>=5)&(abs(channel)<=8),
}
shift_grid = np.linspace(-1.25,1.25,101)

def compute_contrast(flux, distance):
    return float(flux[10] - (flux[10-distance]+flux[10+distance])/2)

def model(w_model, template, w_sample, shift):
    return np.interp(w_sample + shift,w_model,template,left=np.nan,right=np.nan)

def fit(w_model, template, w_sample, observed, train, shifts):
    x = (w_sample-w_sample[10])/10
    winner = None
    for shift in shifts:
        shifted = model(w_model,template,w_sample,shift)
        A = np.column_stack((shifted,np.ones(x.shape),x))
        coefficients, _, rank, _ = np.linalg.lstsq(A[train],observed[train],rcond=None)
        if rank!=3 or not .5<=coefficients[0]<=2:
            continue
        prediction = A @ coefficients
        train_error = float(np.sqrt(np.mean((observed[train]-prediction[train])**2)))
        if winner is None or train_error<winner[0]:
            winner=train_error,float(shift),coefficients,prediction
    if winner is None:
        raise ValueError("No fit with the declared amplitude interval")
    return winner

def evaluation(w_model,template,w_sample,observed,train,shifts):
    error,shift,c,predicted = fit(w_model,template,w_sample,observed,train,shifts)
    validation=inner_domain&~(train|core)
    adjusted=observed-predicted
    raw=observed-model(w_model,template,w_sample,0)
    return dict(trainRms=error,wingValidationRms=float(np.sqrt(np.mean(adjusted[validation]**2))),
                shiftAngstrom=shift,amplitude=float(c[0]),atShiftBoundary=abs(shift)==1.25,
                coreResidual=adjusted[core].tolist(),
                coreContrasts={str(i):compute_contrast(adjusted,i) for i in (1,2)},
                rawContrasts={str(i):compute_contrast(raw,i) for i in (1,2)})

# Same measured profile, controlled wavelength shift and an untouched training split.
wl=np.asarray(wave["A785"])
data=cubes["A785"]["bilinear"][0]
template=np.median(data[:,target],axis=1)
expected=.375
simulated=1.07*model(wl,template,wl,expected)+54+11*(wl-wl[10])/10
checked=evaluation(wl,template,wl,simulated,splits["near"],shift_grid)
changed=simulated.copy()
changed[10]-=110000
checked_local=evaluation(wl,template,wl,changed,splits["near"],shift_grid)
if abs(checked["shiftAngstrom"]-expected)>1e-8 or abs(checked["coreContrasts"]["2"])>1e-6:
    raise ValueError("Shift injection was not recovered")
if checked["shiftAngstrom"]!=checked_local["shiftAngstrom"] or abs(checked_local["coreContrasts"]["2"]+110000)>1e-6:
    raise ValueError("Target injection leaked into training")

labels=[("A785","A826"),("A818","A826"),("A785","A818")]
rows=[]
for reference, science in labels:
    for mode in ("bilinear","nearest"):
        source, ok_l=cubes[reference][mode]
        observed,ok_r=cubes[science][mode]
        w_l=np.asarray(wave[reference])
        w_r=np.asarray(wave[science])
        valid=ok_l&ok_r
        if int((target&valid).sum())!=25:
            raise ValueError("Fewer than 25 verified local pixels")
        for region,footprint in (("target",target),("1.5-6", (distance>=1.5)&(distance<6)),
                                 ("6-10",(distance>=6)&(distance<10))):
            mask=footprint&valid
            f=np.median(source[:,mask],axis=1)
            g=np.median(observed[:,mask],axis=1)
            for split, train in splits.items():
                rows.append(dict(reference=reference,science=science,resampling=mode,region=region,
                                 pixels=int(mask.sum()),wingSplit=split,
                                 zeroShift=evaluation(w_l,f,w_r,g,train,(0.,)),
                                 flexibleShift=evaluation(w_l,f,w_r,g,train,shift_grid)))

report=dict(schema="BKL046_30DOR_WING_FIT_CORE_HOLDOUT_V1",extractionSha256=source_pin,
            unit="1e-20 erg/s/cm2/Angstrom per spatial pixel",shiftIntervalAngstrom=[-1.25,1.25],
            fit="Region-median flux spectrum. Fit shift, amplitude, offset and affine slope on named wing split.",
            limitation="Single linear-interpolation wavelength shift. Scope excludes line-spread changes and spatially varying shifts.",
            injection=dict(expectedShiftAngstrom=expected,observedShiftAngstrom=checked["shiftAngstrom"],
                           coreNull=checked["coreContrasts"]["2"],injectedCore=checked_local["coreContrasts"]["2"]),
            results=rows,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as file:
    file.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
