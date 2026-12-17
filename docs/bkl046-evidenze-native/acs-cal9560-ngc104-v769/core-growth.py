from collections import Counter
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

base, extra, prior, ledger, out, packages=map(Path,sys.argv[1:])
def pinned(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path.name} pin mismatch")
    return raw

src=pinned(prior,"928f326a767ab869c2cb120b2dfde22c894398d062442a10caa43fdad8a070a9").decode()
cut="\nmotions=["
if src.count(cut)!=1:
    raise ValueError("Pinned registration declarations missing")
sys.argv=[str(prior),str(base),str(out),str(packages)]
ns={"__name__":"fixed_engine"}
exec(compile(src.split(cut)[0],str(prior),"exec"),ns)
import ast
sample_def=[n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=="sample"]
if len(sample_def)!=1:
    raise ValueError("Pinned sample function differs")
ns["radii"]=[75000,80000,85000]
exec(compile(ast.Module(body=sample_def,type_ignores=[]),str(prior),"exec"),ns)
np,fits=ns["np"],ns["fits"]
rows=json.loads(pinned(ledger,"3d52eaa8c6de6eee8c53fea4088b249ca2e5eb3b089441fe0df16e50573ecd0a"))
new=json.loads(pinned(extra/"fits-manifest.json","913a124fcdc927b7b10e11dce75b81ce0d76a6820f1df27a6ef9deb967321765"))
new_ids=("j6ko02jfq","j6ko02jgq","j6ko02hwq","j6ko02hxq")
expected=dict(zip(new_ids,(1.2,1.2,120,120)))
if {r["root"] for r in new}!=set(new_ids):
    raise ValueError("Exposure repetition tuple differs")
frames=dict(zip(ns["ids"],ns["frames"]))
for row in new:
    root=row["root"]
    file=extra/row["file"]
    with file.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=row["sha256"]:
            raise ValueError(f"{root} digest mismatch")
    with fits.open(file,memmap=False) as image:
        p=image[0].header
        sci=image["SCI",1]
        h=sci.header
        if p["PROPOSID"]!=9560 or p["CCDGAIN"]!=2 or p["CCDAMP"]!="A" or p["EXPTIME"]!=expected[root] or p["ROOTNAME"].lower()!=root:
            raise ValueError("Detector or timing mismatch")
        if (h["CCDCHIP"],h["LTV1"],h["LTV2"])!=(1,-1534,-512) or sci.data.shape!=(1024,1024):
            raise ValueError("Normalized detector coordinates differ")
        frames[root]=(sci.data.astype(np.float64),image["DQ",1].data.astype(np.uint16),{"EXPTIME":p["EXPTIME"]})
registration=dict(rows["registration"])
for root in new_ids:
    active=ns
    if expected[root]==1.2:
        declarations=src.split(cut)[0]
        if declarations.count('stamp[2,2]<500')!=1:
            raise ValueError('Centroid floor marker changed')
        active={"__name__":"short_engine"}
        exec(compile(declarations.replace('stamp[2,2]<500','stamp[2,2]<80'),str(prior),'exec'),active)
    _,registration[root]=active["estimate"](frames[root],2 if expected[root]==120 else 1)
    registration[root]['centroidFloorElectrons']=80 if expected[root]==1.2 else 500

yy,xx=np.mgrid[-9:10,-9:10]
rsq=yy**2+xx**2
ring=(rsq>=36)&(rsq<=81)
small=(rsq<=2)
wide=(rsq<=25)
order=(new_ids[0],new_ids[1],ns["ids"][0],ns["ids"][1],ns["ids"][2],ns["ids"][3],new_ids[2],new_ids[3])

def measure(root, ref):
    rate=frames[root][2]["EXPTIME"]
    motion=registration[root]
    shift=np.asarray(motion["translationPx"] if motion else (0,0))
    x,y=np.rint(ref+shift).astype(int)
    sci,dq,_=frames[root]
    patch=sci[y-9:y+10,x-9:x+10]
    flags=dq[y-9:y+10,x-9:x+10]
    good=ring&(flags==0)&np.isfinite(patch)
    if np.count_nonzero(good)<.9*np.count_nonzero(ring):
        return {"status":"BACKGROUND"}
    corrected=patch-np.median(patch[good])
    if np.any(flags[small]) or np.sum(corrected[small])<=0:
        return {"status":"CORE_DQ_OR_FLUX"}
    inner=float(np.sum(corrected[small])/rate)
    outer=float(np.sum(corrected[wide])/rate) if not np.any(flags[wide]) else None
    col=ns["sample"](frames[root],ref+shift)
    return {"status":"OK","coreElectronsSecond":inner,"fivePixelElectronsSecond":outer,
            "peakElectrons":float(patch[small].max()),"columnRunsAt75k80k85k":col["highColumnRuns"]}

report_rows=[]
for row in rows["sources"]:
    key=row["status"]
    if key not in ("REPEATED_COLUMN_PLATEAU_CANDIDATE","UNSATURATED_CONTROL"):
        continue
    pos=np.array(row["referencePixel"])
    samples=[measure(root,pos) for root in order]
    outcome={"pixel":row["referencePixel"],"group":key,"measurements":dict(zip(order,samples))}
    if all(m["status"]=="OK" for m in samples):
        core=np.array([m["coreElectronsSecond"] for m in samples])
        inner=[float(np.mean(z)) for z in (core[:2],core[2:4],core[4:])]
        outcome["shortVsVeryShortCoreRatio"]=inner[1]/inner[0]
        outcome["longVsShortCoreRatio"]=inner[2]/inner[1]
        outcome["longPlateauOnAllFour"]=all(m["columnRunsAt75k80k85k"][1]>=2 for m in samples[4:])
    report_rows.append(outcome)
summary={}
for group in ("REPEATED_COLUMN_PLATEAU_CANDIDATE","UNSATURATED_CONTROL"):
    people=[r for r in report_rows if r["group"]==group]
    good=[r for r in people if "shortVsVeryShortCoreRatio" in r]
    st=[r["shortVsVeryShortCoreRatio"] for r in good]
    lt=[r["longVsShortCoreRatio"] for r in good]
    summary[group]={"candidates":len(people),"allEightCleanCore":len(good),
                    "allFourLongsPlateau":sum(x["longPlateauOnAllFour"] for x in good),
                    "shortVsVeryShortCoreRatioMinMedianMax":list(np.quantile(st,[0,.5,1])) if st else None,
                    "longVsShortCoreRatioMinMedianMax":list(np.quantile(lt,[0,.5,1])) if lt else None}
result={"orderedExposureIds":order,"registration":registration,"summary":summary,
        "rows":report_rows,"scientificClosures":0,
        "scope":"Nominal exposure-normalized 3x3 central-aperture sums for two 1.2 s, two 12 s and four 120 s observations. No shutter-timing correction. Long core suppression is distinguished from aperture flux recovery."}
(out/"core-growth.json").write_text(json.dumps(result,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"summary":summary,"registrationNew":{root:registration[root] for root in new_ids}}))