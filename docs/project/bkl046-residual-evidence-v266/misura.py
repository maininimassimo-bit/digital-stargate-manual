import ast
from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
import re
import runpy
import shutil
import sys
import tarfile

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
import numpy as np

root=Path(__file__).resolve().parent
baseline=Path("O:/BKL046-NGC288-recupero-carica-v1")
diagnostic=Path("O:/BKL046-NGC288-DQ4096-esclusioni-v1")

def digest(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def check(p,pin):
    assert digest(p)==pin,p
    return p

def load(p,pin):
    return json.loads(check(p,pin).read_bytes())

def require(ok, label):
    if not ok:
        raise ValueError(label)

def export(opts,roots,replay):
    result=root/"export"/"result"
    if not replay:
        path=check(Path("O:/BKL046-NGC288-CALACS-FLT-v1/verifica-esito.py"),opts["extractorSha"])
        node,=(n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=="unpack")
        scope=dict(base=root,roots=roots,verify=require,sha=digest,shutil=shutil,tarfile=tarfile,
                   PurePosixPath=PurePosixPath,re=re)
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),"exec"),scope)
        folder,records=scope["unpack"]()
        assert folder==result
    else:
        records={p.relative_to(result.parent).as_posix():dict(bytes=p.stat().st_size,sha256=digest(p))
                 for p in result.rglob("*") if p.is_file()}
    assert (result/"exit.txt").read_text().strip()=="0"
    return result,records

def chips(h,rid,fresh):
    h.verify("exception")
    p=h[0].header
    assert p["ROOTNAME"].lower()==rid and p["EXPTIME"]==130 and p["PROPOSID"]==10775
    assert p["CCDGAIN"]==2 and "F606W" in (p["FILTER1"],p["FILTER2"])
    assert p["CAL_VER"]=="10.4.1 (08-Aug-2025)"
    if fresh:
        assert p["PCTECORR"]=="OMIT"
    out={}
    for s in (x for x in h if x.name=="SCI"):
        assert s.shape==(2048,4096) and s.header["BUNIT"]=="ELECTRONS"
        assert tuple(s.header[k] for k in ("LTV1","LTV2","LTM1_1","LTM2_2"))==(0,0,1,1)
        out[s.header["CCDCHIP"]]=(s,h["ERR",s.ver],h["DQ",s.ver])
    assert set(out)=={1,2}
    return out

def main():
    raw=(root/"protocollo.json").read_bytes()
    opts=json.loads(raw)
    pattern=load(root/"manifest.json",opts["inputManifestSha"])
    variants=load(root/"varianti.json",opts["seedConfigSha"])
    refs=load(baseline/"protocollo.json",opts["baselineProtocolSha"])
    archived=load(baseline/"manifest.json",opts["baselineManifestSha"])
    report=load(baseline/"riscontro.json",opts["baselineReportSha"])
    cf=load(diagnostic/"riscontro.json",opts["counterfactualReportSha"])
    builder=runpy.run_path(str(check(baseline/"verifica.py",opts["baselineProgramSha"])))
    assert digest(baseline/"fotometria.json")==refs["pins"]["fotometria.json"]
    truth=builder["references"](refs)
    roots=tuple(sorted(pattern["exposures"]))
    assert len(roots)==8 and {x["root"] for x in variants}==set(roots)
    for v in variants:
        assert pattern["files"][v["file"]]["sha256"]==v["originalSha256"] and v["changedKeyword"]=="PCTECORR"
        assert v["oldValue"]=="PERFORM" and v["newValue"]=="OMIT"
        check(root/"inputs"/v["file"],v["sha256"])
    paths,files=export(opts,roots,sys.argv[1:]==["--replay-export"])
    pam={c:fits.getdata(check(baseline/f"wfc{c}_newpam.fits",refs["pins"][f"wfc{c}_newpam.fits"])) for c in (1,2)}
    candidates={(x["root"],x["source"]):x for x in cf["cases"]}
    exposures=[]
    records=[]
    for item,entry in zip(archived,report["exposures"],strict=True):
        rid=item["root"]
        assert rid==entry["root"] and pattern["exposures"][rid]["calibratedSha256"]==item["sha256"]
        folder=paths/rid
        code=int((folder/"calacs-exit.txt").read_text())
        exposures.append(dict(root=rid,code=code))
        if code:
            continue
        assert not (folder/f"{rid}_flc.fits").exists()
        old=check(baseline/item["name"],item["sha256"])
        with fits.open(old,memmap=False) as old_h, fits.open(folder/item["name"],memmap=False) as new_h:
            a,b=chips(old_h,rid,False),chips(new_h,rid,True)
            assert all(new_h[0].header[key]=="jref$"+name
                       for key,name in pattern["exposures"][rid]["archiveReferences"].items())
            for c in (1,2):
                assert np.count_nonzero(b[c][2].data & np.uint16(4096))==0
            for uid, prior in entry["results"].items():
                link=(rid,uid)
                candidate=candidates.get(link)
                pre=dict(root=rid,source=uid,archiveStatus=prior["status"],counterfactual=bool(candidate))
                if "projectedXY" not in prior:
                    records.append(dict(pre,status="NO_ARCHIVE_PROJECTION"))
                    continue
                chip=prior["chip"]
                x,y=prior["centerXY"]
                sl=np.s_[y-12:y+13,x-12:x+13]
                old_s,old_e,old_q=(h.section[sl] for h in a[chip])
                new_s,new_e,new_q=(h.section[sl] for h in b[chip])
                assert old_s.shape==new_s.shape==(25,25)
                clean=builder["measure"](b[chip][0],b[chip][2],pam[chip],prior["projectedXY"],
                                         prior["nearestBrightNeighborPx"],truth[uid],refs)
                records.append(dict(pre,status=clean["status"],measurement=clean,
                    sciIdentical=bool(np.array_equal(old_s,new_s,equal_nan=True)),
                    errIdentical=bool(np.array_equal(old_e,new_e,equal_nan=True)),
                    otherDQBitsChanged=int(np.count_nonzero((old_q^new_q)&np.uint16(65535^4096))),
                    counterfactualMatch=(clean==candidate["recomputed"] if candidate else None)))
    admitted=lambda record:record["status"]=="MEASURED" and record["measurement"]["withinFivePctBothBackgrounds"]
    out=dict(protocolSha256=sha256(raw).hexdigest(),files=files,exposures=exposures,cases=records,
        counts=Counter(x["status"] for x in records), measuredWithinTolerance=sum(map(admitted,records)),
        counterfactualExactMatches=sum(r.get("counterfactualMatch") is True for r in records),
        counterfactualFreshMeasured=sum(r["counterfactual"] and r["status"]=="MEASURED" for r in records),
        counterfactualWithinTolerance=sum(r["counterfactual"] and admitted(r) for r in records),
        calibrationCompleted=all(r["code"]==0 for r in exposures) and len(exposures)==8,
        scientificClosures=0,nativePixInsightRuns=0)
    payload=json.dumps(out,sort_keys=True,indent=2,allow_nan=False)+"\n"
    receipt=root/"riscontro.json"
    if sys.argv[1:]==["--replay-export"]:
        assert receipt.read_bytes()==payload.encode()
    else:
        with receipt.open("xb") as target:
            target.write(payload.encode())
    print({k:v for k,v in out.items() if k not in ("files","cases")})

if __name__=="__main__":
    main()
