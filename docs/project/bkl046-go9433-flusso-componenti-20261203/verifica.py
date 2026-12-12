"""Fixed-center two-component ePSF photometry on registered GO-9433 pairs."""
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys

archive, work, packages, epsf_path = map(Path, sys.argv[1:])
sys.path.insert(0,str(packages))
import numpy as np
from astropy.io import fits

def read(path, pin=None):
    raw = path.read_bytes()
    if pin is not None and sha256(raw).hexdigest() != pin:
        raise ValueError(f"Different pinned source: {path.name}")
    return raw

protocol_sha = "fee33dc2ed5478e387021facb8890a38290da297529bbda2faf22a19ee4dd99c"
p = json.loads(read(work / "protocollo.json", protocol_sha))
read(epsf_path,p["psfEngineSha256"])
epsf = runpy.run_path(str(epsf_path))
model_path = archive / "DSG-Shared-BKL046-NGC6341-ePSF-05c71a37d6ea" / "STDPSF_ACSWFC_F606W_SM3.fits"
model = fits.getdata(io.BytesIO(read(model_path,p["psfModelSha256"]))).astype(float)
if model.shape != (90,101,101) or not np.isfinite(model).all():
    raise ValueError("Invalid ePSF geometry")

parent = archive / "BKL046-GO9433-coppie-saturazione-fisica-20261203"
prior = json.loads(read(parent / "riscontro.json", p["previousResultSha256"]))
recipe = parent / "verifica.py"
code = read(recipe,p["previousScriptSha256"]).decode()
head, boundary, _ = code.partition("\nif len(rows)!=66:")
anchor = '            peaks = scope["local_neighbours"](frame,stamp_dq,errors,disk,background)'
if not boundary or head.count(anchor) != 1 or head.count("    del short_data") != 1:
    raise ValueError("Pinned parent boundary differs")
head = head.replace("    del short_data", "    # Short data remain visible to the paired fit.")
head = head.replace(anchor,
    '            paired(row, short_data[chip], long_data[chip], short_xy, long_xy, scope)\n'+anchor)

def window(spec, centers, engine):
    data,dq,_,chip,_ = spec
    primary = centers[0]
    stamp = engine["stamp"](data,primary)
    flags = engine["stamp"](dq,primary)
    if stamp is None:
        return None
    center = np.rint(primary).astype(int)
    xx = center[0] + engine["xx"]
    yy = center[1] + engine["yy"]
    distances = [(xx-pos[0])**2 + (yy-pos[1])**2 for pos in centers]
    offsets = [(xx-pos[0], yy-pos[1]) for pos in centers]
    pams = [float(engine["pams"][chip][round(pos[1]),round(pos[0])]) for pos in centers]
    return dict(data=stamp.astype(float), valid=(flags==0)&np.isfinite(stamp), distances=distances,
                offsets=offsets, pams=pams, centers=centers, chip=chip)

def estimate(item, common):
    support = np.count_nonzero(common)
    if support < p["minimumCommonPixels"]:
        return dict(state="LOW_SUPPORT", pixels=int(support))
    psfs = [epsf["psf_at"](np,model,pos,item["chip"]) for pos in item["centers"]]
    columns = [epsf["sample"](np,psf,dx[common],dy[common])
               for psf,(dx,dy) in zip(psfs,item["offsets"],strict=True)]
    matrix = np.column_stack((*columns,np.ones(support)))
    norms = np.linalg.norm(matrix,axis=0)
    if min(norms) <= 0:
        return dict(state="RANK",pixels=int(support))
    design = matrix/norms
    fitted,_,rank,sing = np.linalg.lstsq(design,item["data"][common],rcond=None)
    amp = (fitted/norms)[:2]*item["pams"]
    if rank != 3 or not np.isfinite(amp).all() or min(amp) <= 0:
        return dict(state="NONPOSITIVE_OR_RANK",pixels=int(support),rank=int(rank))
    residual = item["data"][common]-design@fitted
    return dict(state="MEASURED",pixels=int(support),fluxElectrons=amp.tolist(),
                scaledCondition=float(sing[0]/sing[-1]),residualRms=float(np.sqrt(np.mean(residual**2))))

fits_out = {}
def paired(row, short_data, long_data, short_centers, long_centers, engine):
    regions = [window(spec, centers, engine) for spec,centers in
               ((short_data,short_centers),(long_data,long_centers))]
    if any(v is None for v in regions):
        raise ValueError("Parent accepted an invalid stamp")
    near_both = np.logical_and.reduce([item["valid"] &
                                     (np.minimum(*item["distances"]) <= p["supportRadiusPixels"]**2)
                                     for item in regions])
    wings = near_both & np.logical_and.reduce([np.minimum(*v["distances"]) >
                                               p["wingsClearRadiusPixels"]**2 for v in regions])
    calculations = {}
    for name,use in (("maskedUnion",near_both),("maskedWings",wings)):
        short,long = [estimate(item,use) for item in regions]
        record = dict(short=short,long=long)
        if short["state"] == long["state"] == "MEASURED":
            scale = np.asarray(long["fluxElectrons"])/np.asarray(short["fluxElectrons"])/34
            record.update(componentRelativeOffset=(scale-1).tolist(),
                          longVsShortFluxRatioOfCompanionToPrimary=float(scale[1]/scale[0]-1))
        calculations[name] = record
    fits_out[row["exposure"],tuple(row["pair"])] = calculations

namespace = {"__file__":str(recipe),"paired":paired}
original = sys.argv
try:
    sys.argv = [str(recipe),str(archive),str(parent),str(packages)]
    exec(compile(head,str(recipe),"exec"),namespace)
finally:
    sys.argv = original
if namespace["rows"] != prior["rows"]:
    raise ValueError("Prior physical pair result did not replay")

def stats(values):
    return dict(count=len(values),medianSigned=float(np.median(values)),
                p90Absolute=float(np.quantile(np.abs(values),.90)),
                within10Percent=sum(abs(v)<=.10 for v in values)) if values else dict(count=0)

examples = []
for r in prior["rows"]:
    if r["state"]!="MEASURED":
        continue
    key = r["exposure"],tuple(r["pair"])
    examples.append(dict(exposure=r["exposure"],pair=r["pair"],primary=r["primary"],
                         primaryCenterFullWell=bool(r["primaryCoreDq"]["centerPixelBits"]&256),
                         measurements=fits_out[key]))
summary = {}
for group,selection in (("primaryFullWell",True),("other",False)):
    selected = [r for r in examples if r["primaryCenterFullWell"]==selection]
    summary[group] = dict(cases=len(selected),models={})
    for name in ("maskedUnion","maskedWings"):
        rows = [r["measurements"][name] for r in selected]
        valid = [r for r in rows if "componentRelativeOffset" in r]
        summary[group]["models"][name] = dict(valid=len(valid),
            shortStates=Counter(r["short"]["state"] for r in rows),
            longStates=Counter(r["long"]["state"] for r in rows),
            primary=stats([r["componentRelativeOffset"][0] for r in valid]),
            companion=stats([r["componentRelativeOffset"][1] for r in valid]),
            contrast=stats([r["longVsShortFluxRatioOfCompanionToPrimary"] for r in valid]))
print(json.dumps(dict(schema="BKL046_GO9433_PAIRED_COMPONENT_PHOTOMETRY_RESULT_V1",
                      protocolSha256=protocol_sha,parentRowsReplayed=len(prior["rows"]),
                      summary=summary,rows=examples,nativeExecutions=0,scientificClosures=0),
                 indent=2,allow_nan=False))