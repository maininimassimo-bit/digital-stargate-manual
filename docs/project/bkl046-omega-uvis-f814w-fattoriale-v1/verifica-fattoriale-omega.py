"""Attribute Omega UVIS changes to a fixed two-by-two comparison."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
raw=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-v2")
registered=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2")
baseline=Path(r"O:\BKL046-UVIS-F814W-omega-FPR-v1\riscontro-fotometria-dq-archivio.json")
loss=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-perdite-v1\riscontro-perdita-supporto-omega.json")
deps=run_path(str(raw/"verifica-wcs-relativa-omega.py"))
np,fits=(deps[k] for k in ("np","fits"))
modes=(("A0",raw,"control"),("A256",raw,"candidate"),
       ("F0",registered,"control"),("F256",registered,"candidate"))
comparisons=(("A0","A256"),("F0","F256"),("A0","F0"),("A256","F256"))

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def read(path):
    return json.loads(path.read_bytes())

def result_key(row):
    return row["gaiaDR3"],row["long"]

def status(row):
    return row["status"]

def passed(row):
    return bool(row.get("longAgreesWithinFivePct"))

def transition(a,b):
    return f"{a} -> {b}"

def mask_patterns(receipts):
    collect={}
    leaves=[n.removeprefix("control-") for n in receipts[raw]["manifest"] if n.startswith("control-")]
    assert len(leaves)==4
    for leaf in sorted(leaves):
        with DetectorPatterns() as item:
            for bit,(label,folder,mode) in enumerate(modes):
                name=f"{mode}-{leaf}"
                path=folder/"export"/name
                assert digest(path)==receipts[folder]["manifest"][name]
                item.add(path,bit)
            hist=item.counts()
        collect[leaf]=dict(table={f"{i:04b}":int(v) for i,v in enumerate(hist)},pixels=int(hist.sum()))
    return collect

class DetectorPatterns:
    def __enter__(self):
        self.pattern=None
        return self
    def __exit__(self,*_):
        self.pattern=None
    def add(self,path,bit):
        image=fits.getdata(path)
        assert image.shape==(2051,4096) and set(np.unique(image))=={0,1}
        if self.pattern is None:
            self.pattern=np.zeros(image.shape,dtype=np.uint8)
        self.pattern|=(image==0).astype(np.uint8)<<bit
    def counts(self):
        return np.bincount(self.pattern.ravel(),minlength=16)

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    originals=read(baseline)
    trials={"archived":{result_key(r):r for r in originals["trials"]}}
    source_receipts={p:read(p/"esito-guest.json") for p in (raw,registered)}
    assert not source_receipts[raw].get("linuxGuestVerifiedRegisteredWcs")
    assert source_receipts[registered]["linuxGuestVerifiedRegisteredWcs"]
    for receipt in source_receipts.values():
        assert receipt["onlyParameterChanged"]=="driz_sep_bits" and receipt["maskFiles"]==8
    paths={}
    controls={}
    for folder in (raw,registered):
        control=folder/"controlli-indipendenti.json"
        controls[folder]=read(folder/"riscontro-controlli-indipendenti.json")
        assert controls[folder]["selectionSha256"]==digest(control)
        assert sum(controls[folder]["contingency"].values())==1024
    assert (raw/"controlli-indipendenti.json").read_bytes()==(registered/"controlli-indipendenti.json").read_bytes()
    for label,folder,mode in modes:
        path=folder/f"riscontro-fotometria-{mode}.json"
        item=read(path)
        assert item["qualifiedAstrometrySha256"]==originals["qualifiedAstrometrySha256"]
        assert item["gaiaScienceCatalogueSha256"]==originals["gaiaScienceCatalogueSha256"]
        assert item["guestReceiptSha256"]==digest(folder/"esito-guest.json")
        assert item["shortMasks"]=="archived" and item["peerPixelMargin"]==4
        assert item["dqMode"]==mode and len(item["trials"])==892
        trials[label]={result_key(r):r for r in item["trials"]}
        paths[label]=digest(path)
    assert all(len(t)==892 and set(t)==set(trials["archived"]) for t in trials.values())
    cases=sorted(trials["archived"])
    summary={}
    for a,b in comparisons:
        state=Counter(transition(status(trials[a][k]),status(trials[b][k])) for k in cases)
        change=Counter(transition(passed(trials[a][k]),passed(trials[b][k])) for k in cases)
        differences=[trials[b][k]["included"]-trials[a][k]["included"] for k in cases
            if "included" in trials[a][k] and "included" in trials[b][k]]
        summary[f"{a}_to_{b}"]=dict(status=state,fivePct=change,comparableSupportPairs=len(differences),
            supportPixelChange=dict(up=sum(d>0 for d in differences),down=sum(d<0 for d in differences),
            same=sum(d==0 for d in differences),min=min(differences,default=None),
            max=max(differences,default=None)))
    focus=[]
    loss_raw=read(loss)
    for item in loss_raw["cases"]:
        k=(item["gaiaDR3"],item["long"])
        focus.append(dict(gaiaDR3=k[0],long=k[1],results={label:dict(status=status(rows[k]),passed=passed(rows[k]),
            included=rows[k].get("included"),annuli=rows[k].get("annuli")) for label,rows in trials.items()}))
    result=dict(caseCount=len(cases), reportSha256=paths,baselineSha256=digest(baseline),lossSha256=digest(loss),
        settings=dict(A0="archive WCS, bit 0",A256="archive WCS, bit 256",
            F0="FPR WCS, bit 0",F256="FPR WCS, bit 256"),
        domains="Registration changes both mask generation and mapping of the same 4-pixel peer margin.",
        inOrderFromLeastSignificantBit=[label for label,_,_ in modes], maskFullDetector=mask_patterns(source_receipts),
        controls={("archive" if p==raw else "fpr"):v["contingency"] for p,v in controls.items()},
        withinFivePct={label:sum(passed(r) for r in rows.values()) for label,rows in trials.items()},
        pairedTransitions=summary,focalCases=focus, scientificClosures=0,nativePixInsight=False)
    payload=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-fattoriale-omega.json"
    if verify:assert out.read_bytes()==payload
    else:
        with out.open("xb") as f:f.write(payload)
    print(json.dumps({k:result[k] for k in ("caseCount","withinFivePct","controls")}))
if __name__=="__main__":
    main()

