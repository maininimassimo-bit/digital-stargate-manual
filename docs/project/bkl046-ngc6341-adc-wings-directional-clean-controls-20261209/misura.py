"""Use clean-core short-exposure controls to test ADC-wing directional sensitivity."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

h,local,output=map(Path,sys.argv[1:])
control=h/"BKL046-NGC6341-controllo-riferimenti-adc-20261203"
ref=h/"BKL046-NGC6341-riferimenti-adc-20261203"
cohort=h/"BKL046-NGC6341-coorte-posa-corta-20261203"
wfit=h/"BKL046-GO9433-ali-sature-20261203"/"verifica.py"
prior=h/"BKL046-NGC6341-ADC-Ali-Direzionali-20261209"
pins={
    "controlCode":"da220de0302a877709bef6ac6cda41031a759230a5c050fe2d60018db4db7690",
    "controlReport":"de71e610e519696396a3fb5ca7b013439a4774ec29f3a6773de7d4e3d79fcd21",
    "priorDirectional":"2ec88dd823471e76b4d5b12fa711cefb0979c306f4b4f0799546bbb9cd1df1b3",
    "wingCode":"bb196c0ed5dfd053263172dd8294936671baf11afcc591f1af845a3e0f06a3d8",
    "wingDriver":"c6f6d6f43fe229076dd48c454d6aeb3cb87c4ad5981ada05d9aedc13145e915a",
}


def pinned(path,name):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw


def once(source,needle,value):
    if source.count(needle)!=1:
        raise ValueError(f"Different instrumentation boundary: {needle}")
    return source.replace(needle,value)


prior_report=json.loads(pinned(prior/"riscontro.json","priorDirectional"))
wing=h/"BKL046-NGC6341-ali-adc-20261203"/"verifica.py"
wing_scope={"__file__":str(wing),"__name__":"wings"}
exec(compile(pinned(wing,"wingDriver"),str(wing),"exec"),wing_scope)
fit_scope={"__file__":str(wfit),"__name__":"pinned_psf_fit"}
exec(compile(pinned(wfit,"wingCode"),str(wfit),"exec"),fit_scope)
estimate=fit_scope["estimate"]
extend_capture=wing_scope["extend_capture"]
rows=[]
pair_roster=[]


def audit(np,model,methods,stamps,candidates,adc):
    dy,dx=np.mgrid[-6:7,-6:7]
    band=(dx*dx+dy*dy>9)&(dx*dx+dy*dy<=36)
    x,y=dx[band],dy[band]
    positions={(a,b):i for i,(a,b) in enumerate(zip(x,y,strict=True))}
    transposed=np.array([positions[b,a] for a,b in zip(x,y,strict=True)])
    for index,(five,brief) in sorted(stamps.items()):
        group="cleanLong" if index in candidates else ("with4096" if adc[index]&4096 else "without4096")
        row={"candidate":int(index),"group":group}
        wings=[item.get("wing") for item in (five,brief)]
        if any(wing is None for wing in wings):
            rows.append(dict(row,status="INCOMPLETE_STAMP"))
            continue
        common=wings[0]["good"]&wings[1]["good"]
        match=common&common[transposed]
        masks={"symmetricCommon":match,"excludeColumns":match&(abs(x)>1),"excludeRows":match&(abs(y)>1)}
        if masks["excludeColumns"].sum()!=masks["excludeRows"].sum():
            raise ValueError("Directional masks differ in sample count")
        estimates={}
        for name,valid in masks.items():
            a,b=(estimate(np,methods,model,item,valid,False) for item in wings)
            estimates[name]=None if a is None or b is None else float((b/.5079)/(a/5.)-1)
        rows.append(dict(row,status="PAIRED" if all(v is not None for v in estimates.values()) else "FIT_REFUSED",
                         outcomes=estimates,commonPixels=int(common.sum())))


driver=control/"verifica.py"
source=pinned(driver,"controlCode").decode()
needle="                selected.append((other, delta, control, distance))"
source=once(source,needle,needle+"\n                pair_roster.append((label,int(index),int(other)))")
needle="    amendments = {"
source=once(source,needle,needle+'\n        "    shared = load_mask(mask)": "    shared = load_mask(mask)\\n"\n'
    '            \'    shared["capture"] = extend_capture(shared["capture"])\',')
needle="RECORDS[index] = (short[\"chip\"], short[\"xy\"], five_amp, ratios[-1])"
source=once(source,needle,needle+"\\n            STAMPS[index] = (short, brief)")
needle="    NEW.update(compare_controls(np, RECORDS, CONTROLS, adc, report, shared[\"metrics\"]))"
source=once(source,needle,needle+"\\n    audit(np, model, epsf_methods, STAMPS, CONTROLS, adc)")
needle='"NEW": {}, "RECORDS": {}, "compare_controls": compare_controls}'
source=once(source,needle,'"NEW": {}, "RECORDS": {}, "compare_controls": compare_controls,'
    ' "extend_capture":extend_capture,"audit":audit,"STAMPS":{}}')
scope={"__file__":str(driver),"__name__":"adc_controls","extend_capture":extend_capture,
       "audit":audit,"pair_roster":pair_roster}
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
    replay=scope["run"](ref/"verifica.py",ref/"riscontro.json",inputs,Path(temp)/"replay.json")
if replay!=json.loads(pinned(control/"riscontro.json","controlReport")):
    raise ValueError("Historical matched-control analysis did not reproduce")
if len(rows)!=1151 or len(pair_roster)!=21:
    raise ValueError("Unexpected clean/ADC roster")

import numpy as np
summary={}
by_key={row["candidate"]:row for row in rows}
arms=("symmetricCommon","excludeColumns","excludeRows")
for group,count in (("cleanLong",844),("without4096",123),("with4096",184)):
    cohort_rows=[row for row in rows if row["group"]==group]
    if len(cohort_rows)!=count:
        raise ValueError("Stratum changed")
    kept=[row for row in cohort_rows if row["status"]=="PAIRED"]
    summary[group]=dict(candidates=count,paired=len(kept),
        p90={name:float(np.quantile(np.abs([row["outcomes"][name] for row in kept]),.9)) for name in arms},
        columnCloser=sum(abs(r["outcomes"]["excludeColumns"])<abs(r["outcomes"]["excludeRows"]) for r in kept))
matched_pairs={}
for group in ("without4096","with4096"):
    pairs=[(by_key[a],by_key[b]) for label,a,b in pair_roster if label==group
           and by_key[a]["status"]==by_key[b]["status"]=="PAIRED"]
    matched_pairs[group]=dict(n=len(pairs),uniqueControls=len({b["candidate"] for _,b in pairs}),
        pairs=[dict(adc=a["candidate"],control=b["candidate"]) for a,b in pairs],
        medianPairedMagnitudeExcess={name:float(np.median([abs(a["outcomes"][name])-abs(b["outcomes"][name])
                                       for a,b in pairs])) for name in arms})
report=dict(schema="BKL046_NGC6341_ADC_WINGS_DIRECTIONAL_CLEAN_CONTROLS_V1",pins=pins,
            previousCoreControlReproduced=True,fieldCount=1,pairedReferenceExposuresOnly=True,
            priorThreeExposureCohortCount=len(prior_report["rows"]),
            physicalDetectorResponseIsolated=False,nativeExecutions=0,scientificClosures=0,
            summary=summary,matched=matched_pairs,rows=rows)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")