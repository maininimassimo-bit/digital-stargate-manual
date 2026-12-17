"""Test detector-column and row exclusion on matched wings of saturated ACS stars."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

h,local,output=map(Path,sys.argv[1:])
wing_root=h/"BKL046-NGC6341-ali-adc-20261203"
ref=h/"BKL046-NGC6341-riferimenti-adc-20261203"
cohort=h/"BKL046-NGC6341-coorte-posa-corta-20261203"
pins={
    "driver":"c6f6d6f43fe229076dd48c454d6aeb3cb87c4ad5981ada05d9aedc13145e915a",
    "baseline":"42f094dbbffa78403386911077385d0482d96a03d64ac0cf66371ed5d5eb3821",
}


def pinned(path,name):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw


rows=[]


def compare(np,model,methods,stamps,estimate):
    dy,dx=np.mgrid[-6:7,-6:7]
    band=(dx*dx+dy*dy>9)&(dx*dx+dy*dy<=36)
    x,y=dx[band],dy[band]
    positions={(a,b):i for i,(a,b) in enumerate(zip(x,y,strict=True))}
    transpose=np.array([positions[b,a] for a,b in zip(x,y,strict=True)])
    for index,(flags,core,five,brief,long) in sorted(stamps.items()):
        wings=[item.get("wing") for item in (five,brief,long)]
        row=dict(candidate=int(index),flag4096=bool(flags&4096),shortCoreRatio=core)
        if any(wing is None for wing in wings):
            rows.append(dict(row,status="INCOMPLETE_STAMP"))
            continue
        common=np.logical_and.reduce([item["good"] for item in wings])
        symmetry=common&common[transpose]
        masks={"symmetricCommon":symmetry,
               "excludeCentralColumns":symmetry&(abs(x)>1),
               "excludeCentralRows":symmetry&(abs(y)>1)}
        if masks["excludeCentralColumns"].sum()!=masks["excludeCentralRows"].sum():
            raise ValueError("Direction controls must have identical sample counts")
        results={}
        for name,valid in masks.items():
            amp=[estimate(np,methods,model,w,valid,False) for w in wings]
            if any(value is None for value in amp):
                results[name]=dict(usedPixels=int(valid.sum()),valid=False)
                continue
            s5,s1,s90=(value/time for value,time in zip(amp,(5.,.5079,90.),strict=True))
            results[name]=dict(valid=True,usedPixels=int(valid.sum()),longOverFive=s90/s5-1,
                               longOverBrief=s90/s1-1,shortOverFive=s1/s5-1,
                               within10OfBoth=max(abs(s90/s5-1),abs(s90/s1-1))<=.1)
        rows.append(dict(row,status="PAIRED" if all(x["valid"] for x in results.values()) else "FIT_REFUSED",
                         commonPixels=int(common.sum()),results=results))


driver=wing_root/"verifica.py"
source=pinned(driver,"driver").decode()
needle='            \'    WINGS.update(measure(np, model, epsf_methods, TRIPLES, shared["metrics"], estimate))\\n\''
if source.count(needle)!=1:
    raise ValueError("Unexpected ADC instrumentation boundary")
source=source.replace(needle,needle+'\n'
    '            \'    compare(np, model, epsf_methods, TRIPLES, estimate)\\n\'')
# The generated reference program uses a separate execution dictionary.
needle='           "measure": measure, "estimate": wing_env["estimate"]}'
if source.count(needle)!=1:
    raise ValueError("Unexpected ADC instrumentation scope")
source=source.replace(needle,'           "measure": measure, "estimate": wing_env["estimate"], "compare": compare}')
scope={"__file__":str(driver),"__name__":"adc_replay","compare":compare}
exec(compile(source,str(driver),"exec"),scope)
inputs=[
    h/"BKL046-NGC6341-flusso-mascherato-20261203"/"verifica.py",
    cohort/"verifica.py",cohort/"riscontro.json",
    local/"BKL046-GO14949-ePSF-STScI-v1"/"compare_epsf.py",
    local/"BKL046-NGC6341-ePSF-trasferimento-v1"/"STDPSF_ACSWFC_F606W_SM3.fits",
    local/"BKL046-ACS-WFC-runtime-7.2.0",
    local/"BKL046-NGC6341-centroidi-2006-v1"/"centroid_pilot.py",
    local/"BKL046-NGC6341-centroidi-2006-v1"/"pilot-source"/"register_gaia.py",
    local/"BKL046-GO14949-registrazione-profondita-v1"/"transfer.py",
    local/"BKL046-NGC6341-Gaia-geometria-v1",
    local/"BKL046-NGC6341-provenienza-indipendente-v1",
]
with TemporaryDirectory(dir=output.parent) as temp:
    replay=scope["run"](ref/"verifica.py",ref/"riscontro.json",
        h/"BKL046-GO9433-ali-sature-20261203"/"verifica.py",inputs,Path(temp)/"replay.json")
if replay!=json.loads(pinned(wing_root/"riscontro.json","baseline")) or len(rows)!=307:
    raise ValueError("Archived ADC wing study did not reproduce")
if sum(row["flag4096"] for row in rows)!=184:
    raise ValueError("Saturation strata differ")

import numpy as np
summary={}
for flag in (False,True):
    group=[r for r in rows if r["flag4096"]==flag]
    paired=[r for r in group if r["status"]=="PAIRED"]
    if not paired:
        raise ValueError("All directional tests refused")
    arms={}
    for name in ("symmetricCommon","excludeCentralColumns","excludeCentralRows"):
        chosen=[r["results"][name] for r in paired]
        endpoint={key:float(np.quantile(np.abs([x[key] for x in chosen]),.9))
                  for key in ("longOverFive","longOverBrief","shortOverFive")}
        arms[name]=dict(p90Absolute=endpoint,within10Both=sum(x["within10OfBoth"] for x in chosen),
                        minPixels=min(x["usedPixels"] for x in chosen))
    summary[str(flag).lower()]=dict(candidates=len(group),paired=len(paired),arms=arms)
report=dict(schema="BKL046_NGC6341_ADC_WINGS_DIRECTIONAL_EXCLUSION_V1",pins=pins,priorReportReproduced=True,
            samePixelCountsInRowColumnArms=True,columnsExcludedWithinOnePixel=True,
            physicalDetectorResponseIsolated=False,nativeExecutions=0,scientificClosures=0,
            summary=summary,rows=rows)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")