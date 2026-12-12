"""Reuse the frozen v510 estimator for three independent program pairs frozen in v518."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS

here=Path(__file__).parent
repo=here.parent
digest=lambda raw:sha256(raw).hexdigest()
raw=(here/"protocollo.json").read_bytes()
configuration=json.loads(raw)
args=sys.argv[1:]
assert len(args)==2
record_bytes=(here/"acquisizione.json").read_bytes()
assert digest(record_bytes)==args[0]
rec=json.loads(record_bytes)
select=(repo/"BKL046-DECam-bordi-holdout-NOIRLab-v518/selezione.json").read_bytes()
assert rec["selectionSha256"]==digest(select)==configuration["selectionSha256"]
pairs=json.loads(select)["selected"]
prior=repo/"BKL046-DECam-pose-bordi-v510"
assert digest((prior/"riscontro.json").read_bytes())==configuration["priorScienceResultSha256"]
code=(prior/"verifica.py").read_bytes()
plan=(prior/"protocollo.json").read_bytes()
assert digest(code)==configuration["analysisCodeSha256"]
assert digest(plan)==configuration["analysisPlanSha256"]
plan=json.loads(plan)
frames={}
for visit,products in rec["visits"].items():
    assert set(products)=={"sci","dq"} and products["sci"]["identity"]==products["dq"]["identity"]
    loaded={}
    for role,meta in products.items():
        name=meta["file"]
        assert name==f"{visit}-{role}.fits"
        path=here/name
        assert path.stat().st_size==meta["bytes"] and digest(path.read_bytes())==meta["sha256"]
        with fits.open(path,memmap=False) as image:
            hdu=image["S12"]
            assert hdu.data.shape==tuple(plan["scienceShapeYX"])
            if role=="sci":
                assert hdu.header["DETSEC"]==plan["scienceDetsec"]
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore",category=FITSFixedWarning)
                    w=WCS(hdu.header,naxis=2)
                assert w.wcs.ctype[0] in ("RA---TPV","RA---TAN") and any(k.startswith("PV1_") for k in hdu.header)
            loaded[role]=np.array(hdu.data,dtype=np.float32 if role=="sci" else None)
    frames[visit]=(loaded["sci"],loaded["dq"],w)
assert set(frames)=={p[f"{role}Visit"] for p in pairs for role in ("reference","target")}
source=code.decode("utf-8")
first,last="side=plan[","\nrows=[row for ref,tgt"
assert source.count(first)==source.count(last)==1
scope={"np":np,"plan":plan,"frames":frames}
exec(compile(source[source.index(first):source.index(last)],"pinned-v510-estimator.py","exec"),scope)
cases=[]
for pair in pairs:
    for row in scope["transfer"](pair["referenceVisit"],pair["targetVisit"]):
        center=row["held"]["center"]["p95AbsoluteFraction"]
        for band in row["held"].values():
            p95=band["p95AbsoluteFraction"]
            band["relativeToCenter"]=p95/center if p95 is not None and center else None
        row["catalogueDate"]=pair["date"]
        row["proposal"]=pair["proposal"]
        cases.append(row)
summary={}
for band in cases[0]["held"]:
    cells=[r["held"][band] for r in cases]
    p95=[c["p95AbsoluteFraction"] for c in cells if c["p95AbsoluteFraction"] is not None]
    rel=[c["relativeToCenter"] for c in cells if c["relativeToCenter"] is not None]
    summary[band]={"measured":len(p95),"planned":len(cells),"p95RangeFraction":[min(p95),max(p95)] if p95 else None,
                   "relativeToCenterRange":[min(rel),max(rel)] if rel else None,
                   "pairedBlockRange":[min(c["pairedBlocks"] for c in cells),max(c["pairedBlocks"] for c in cells)]}
record={"schema":"BKL046_DECAM_S12_SELECTED_EDGE_TRANSFER_RESULT_V1","protocolSha256":digest(raw),
        "acquisitionSha256":digest(record_bytes),"cases":cases,"summary":summary,
        "distinctSelectedPairs":len(pairs),"nativeStarted":False,"scientificClosure":False}
path=here/args[1]
with path.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(record,out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps(summary,sort_keys=True))