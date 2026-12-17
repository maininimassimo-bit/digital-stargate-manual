from collections import Counter
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import warnings

ROOT=Path("U:/coordinatore-r4-bkl046")
TRIAL=ROOT/"BKL046-F656N-SN1987A-parallelo-20261205"
OLD=ROOT/"BKL046-F656N-NGC6440-intervalli-profilo-v710"
ENGINE=ROOT/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py"
DEPS=Path("O:/BKL046-ACS-WFC-runtime-7.2.0")
SCIPY=ROOT/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy"
PINS=dict(
    q="d34ac97fa0a1ba80d2eff1c2626051ab15fa4779094928c2e4ee938275bccba8",
    plan="c4aeb054079a3ae5ec37133424e895a6770b31c1f85faab4e9832d61b8ca5344",
    ingress="67c8097c52fa30bb6cc8125c05c15238fe32462e5fa3373516e25091a63eeb96",
    code="2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206",
    engine="bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50",
)

def pinned(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return raw

def once(source,before,after):
    if source.count(before)!=1:
        raise ValueError(f"Source layout differs: {before.splitlines()[0]}")
    return source.replace(before,after,1)

records={}
current=None
last_reason=None

def seed(label,sid,coords,height,width):
    global current,last_reason
    current=(label,sid)
    last_reason=None
    frame=records.setdefault(label,{})
    if sid in frame:
        raise ValueError("Repeated star")
    x,y=map(float,coords)
    frame[sid]=dict(geometric=(12<x<width-13 and 12<y<height-13),reason=None)

def reason(value):
    global last_reason
    if last_reason is not None:
        raise ValueError("Duplicate exclusion")
    last_reason=value

def capture(original):
    def measure(science,err,dq,xy,exptime,radius):
        result=original(science,err,dq,xy,exptime,radius)
        if radius!=3:
            return result
        label,sid=current
        row=records[label][sid]
        if result is None:
            if last_reason is None:
                raise ValueError("Missing integer rejection")
            row["reason"]=last_reason
        elif "stamp" not in result:
            if result["fractional"] is not None:
                raise ValueError("Unexpected missing stamp")
            row["reason"]="fractional_core_or_flux"
        else:
            row["reason"]="stamp"
            row["snr"]=float(result["rate"]/result["variance"]**0.5)
            row["fitXY"]=result["xy"]
        if row["geometric"] == (row["reason"]=="outside_chip_margin"):
            raise ValueError("Geometric condition inconsistent")
        return result
    return measure

def instrument(env):
    source=pinned(ENGINE,PINS["engine"]).decode()
    conditions={
        "    if not (12<x<science.shape[1]-13 and 12<y<science.shape[0]-13):":'outside_chip_margin',
        "    if not good[core_search].all():":'masked_or_invalid_core_search',
        "    if not good[around].all():":'masked_or_invalid_centroid_patch',
        "    if weight.sum()<=0:":'no_positive_centroid_weights',
        "    if np.hypot(xc-(x-x0),yc-(y-y0))>1.85:":'centroid_displaced',
    }
    for line,label in conditions.items():
        anchor=line+"\n        return None"
        source=once(source,anchor,line+f"\n        note_rejection({label!r})\n        return None")
    for line,label in (
        ("    if not good[core].all() or sky.sum()<.8*ring.sum():",
         '"masked_or_invalid_integer_aperture" if not good[core].all() else "annulus_support_below_80pct"'),
        ("    if not marked or source <= 0 or source/np.sqrt(var)<12:",
         '"nonpositive_integer_flux" if source <= 0 else "snr_below_12" if marked else "masked_integer_aperture"'),
    ):
        source=once(source,line+"\n        return None",line+f"\n        note_rejection({label})\n        return None")
    source=once(source,"        for sid,seed in zip(ids,xy,strict=True):",
                "        for sid,seed in zip(ids,xy,strict=True):\n            note_seed(label,sid,seed,height,width)")
    env.update(note_seed=seed,note_rejection=reason)
    exec(compile(source,str(ENGINE),"exec"),env)

baseline=json.loads(pinned(TRIAL/"riscontro-uvis2.json",PINS["q"]))
pinned(TRIAL/"ingressi.json",PINS["ingress"])
pinned(TRIAL/"protocollo.json",PINS["plan"])
source=pinned(OLD/"verifica.py",PINS["code"]).decode()
for before,after in {
    'cc09fc6c1b1923c6047379e3ebc10724494a197bf7d592b97bdab41931a10817':PINS["plan"],
    'folder/"gaia-response.json"':'GAIA_CATALOGUE',
    '    engine["photometry"]=p["aperture"](aper["photocall"](engine["photometry"]),aper["fractions"])':
        '    apply_instrumentation(engine)\n    engine["photometry"]=capture_measurement(p["aperture"](aper["photocall"](engine["photometry"]),aper["fractions"]))',
    '    headers,photos={},{}':'    headers,photos={},{}\n    share["split"]=p["split"]',
}.items():
    source=once(source,before,after)
source=once(source,'len(set(all_ids))!=4','len(set(all_ids))!=2')
source=once(source,'len({row["date"] for row in headers.values()})!=4','len({row["date"] for row in headers.values()})!=2')
source=once(source,'sharedVerificationStars=len(verification_ids[0]&verification_ids[1])','sharedVerificationStars=None')
share={}
namespace=dict(__name__="photometric_attrition",GAIA_CATALOGUE=TRIAL/"gaia-response.json",
               apply_instrumentation=instrument,capture_measurement=capture,share=share)
saved=sys.argv
try:
    sys.argv=[str(OLD/"verifica.py"),str(ROOT),str(DEPS)]
    sys.path.insert(0,str(SCIPY))
    exec(compile(source,str(OLD/"verifica.py"),"exec"),namespace)
    with contextlib.redirect_stdout(io.StringIO()) as buffer:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=namespace["FITSFixedWarning"])
            namespace["main"](ROOT,TRIAL)
finally:
    sys.argv=saved
measured=json.loads(buffer.getvalue())
if not all(measured[k]==baseline[k] for k in ("results","headers","gaiaEligible","calibrationSha256")):
    raise ValueError("Instrumentation changed baseline")
pairs=[]
for row in measured["results"]:
    a,b=row["exposures"]
    left,right=records[a],records[b]
    if left.keys()!=right.keys() or len(left)!=measured["gaiaEligible"]:
        raise ValueError("Photometric population differs")
    universe=[sid for sid in left if left[sid]["geometric"] and right[sid]["geometric"]]
    marginal={}
    for name,pop in ((a,left),(b,right)):
        marginal[name]=Counter(pop[sid]["reason"] for sid in universe)
    both=[sid for sid in universe if left[sid]["reason"]==right[sid]["reason"]=="stamp"]
    def group_counts(sample):
        counts=Counter(share["split"](right[sid]["fitXY"]) for sid in sample)
        return [counts[i] for i in range(3)]
    before=group_counts(both)
    if before!=row["sourcesBeforeProfileByBlock"]:
        raise ValueError("Common patch counts differ")
    eligible=[sid for sid in both if min(left[sid]["snr"],right[sid]["snr"])>=20]
    after=group_counts(eligible)
    pairs.append(dict(exposures=[a,b],projectedInsideExactWcsBoth=len(universe),
                      firstExclusionCountsByExposure=marginal,
                      commonIntegerPhotometry=row["common"],commonStampsByGroup=before,
                      commonStampsWithBothSNR20ByGroup=after,eligibleProfileStars=after[1]))
report=dict(schema="BKL046_SN1987A_PARALLEL_F656N_UVIS2_ATTRITION_V1",pins=PINS,
            firstExclusionUsed=True, frozenMeasurementReproduced=True,results=pairs,
            nativeExecutions=0,scientificClosures=0)
encoded=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
with Path(sys.argv[1]).open("xb") as file:
    file.write(encoded)
print(sha256(encoded).hexdigest())
print(json.dumps(pairs))
