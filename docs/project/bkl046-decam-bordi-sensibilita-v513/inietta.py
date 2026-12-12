"""Measure the local P95 response to frozen digital gain perturbations."""
from hashlib import sha256
import json
from pathlib import Path
import sys

here=Path(__file__).parent
repo=here.parent
raw=(here/"protocollo.json").read_bytes()
configuration=json.loads(raw)
digest=lambda raw:sha256(raw).hexdigest()
prior=repo/"BKL046-DECam-bordi-FITS-v512"
result=(prior/"riscontro.json").read_bytes()
source=(prior/"misura.py").read_bytes()
assert digest(result)==configuration["unperturbedResultSha256"]
assert digest(source)==configuration["estimatorSha256"]
out=sys.argv[1]
assert out in ("riscontro.json","replica.json")
code=source.decode("utf-8")
last="\ncases=[]"
assert code.count(last)==1
sys.argv=[str(prior/"misura.py"),configuration["acquisitionSha256"],"not-written.json"]
reader={"__file__":str(prior/"misura.py"),"__name__":"pinned_v512_setup"}
exec(compile(code[:code.index(last)],"pinned-v512-setup.py","exec"),reader)
np,frames,pairs=(reader[key] for key in ("np","frames","pairs"))
transfer=reader["scope"]["transfer"]
history={(x["reference"],x["target"],x["fitHalf"]):x for x in json.loads(result)["cases"]}
cases=[]
for pair in pairs:
    ref,tgt=pair["referenceVisit"],pair["targetVisit"]
    clean,dq,wcs=frames[tgt]
    base=transfer(ref,tgt)
    for row in base:
        expected=history[(ref,tgt,row["fitHalf"])]
        for band,cell in row["held"].items():
            for key in ("targetBlocks","referenceCenterOverlap","pairedBlocks","p95AbsoluteFraction"):
                assert cell[key]==expected["held"][band][key]
    height,width=clean.shape
    yy,xx=np.ogrid[:height,:width]
    distance=np.minimum(np.minimum(xx,width-1-xx),np.minimum(yy,height-1-yy))
    mask=distance<configuration["edgePixels"]
    for pattern in configuration["shapes"]:
        if pattern=="coherent":
            gain=np.ones(clean.shape,dtype=np.int8)
        else:
            assert pattern=="alternating16"
            gain=1-2*((yy//16+xx//16)%2)
        for amplitude in configuration["gainFractions"]:
            for sign in configuration["signs"]:
                altered=clean.copy()
                altered[mask]=clean[mask]*(1+sign*amplitude*gain[mask])
                frames[tgt]=(altered,dq,wcs)
                try:
                    got=transfer(ref,tgt)
                finally:
                    frames[tgt]=(clean,dq,wcs)
                for before,after in zip(base,got,strict=True):
                    assert before["fitHalf"]==after["fitHalf"]
                    assert before["trainRetained"]==after["trainRetained"] and before["held"]["center"]==after["held"]["center"]
                    old,new=(row["held"]["0-64"] for row in (before,after))
                    assert all(old[k]==new[k] for k in ("pairedBlocks","targetBlocks","referenceCenterOverlap"))
                    delta=new["p95AbsoluteFraction"]-old["p95AbsoluteFraction"]
                    cases.append({"target":tgt,"reference":ref,"fitHalf":before["fitHalf"],"pattern":pattern,
                                  "gainFraction":sign*amplitude,"deltaP95Fraction":delta,
                                  "relativeP95Change":delta/old["p95AbsoluteFraction"]})
summary={}
for magnitude in configuration["gainFractions"]:
    cells=[c for c in cases if abs(c["gainFraction"])==magnitude]
    summary[str(magnitude)]={"contrasts":len(cells),
        "relativeP95ChangeRange":[min(c["relativeP95Change"] for c in cells),
                                  max(c["relativeP95Change"] for c in cells)],
        "deltaP95RangeFraction":[min(c["deltaP95Fraction"] for c in cells),
                                 max(c["deltaP95Fraction"] for c in cells)]}
record={"schema":"BKL046_DECAM_S12_EDGE_INJECTION_RESULT_V1","protocolSha256":digest(raw),
        "unperturbedReplayMatches":True,"centerAndSupportUnchanged":True,"distinctPairs":len(pairs),
        "cases":cases,"summary":summary,"scienceFilesMutated":False,"nativeStarted":False,"scientificClosure":False}
with (here/out).open("x",encoding="utf-8",newline="\n") as file:
    json.dump(record,file,sort_keys=True,indent=2)
    file.write("\n")
print(json.dumps(summary,sort_keys=True))