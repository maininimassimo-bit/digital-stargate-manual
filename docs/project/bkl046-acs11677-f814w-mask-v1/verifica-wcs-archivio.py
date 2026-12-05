"""Check the unmodified archived WCS used by the equal-exposure mask run."""
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
previous=Path(r"O:\BKL046-ACS11677-F814W-10s-v1")
native=run_path(str(previous/"verifica-carica-10s.py"))
common=run_path(r"O:\BKL046-NGC2808-F814W-preflight-v1\verifica-distorsione-f814w.py")
prior=native["prior"]
np,fits,WCS,Time=(prior[k] for k in ("np","fits","WCS","Time"))
threshold=0.75

def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    previous_file=previous/"riscontro-carica-f814w-11677-10s.json"
    test=json.loads(previous_file.read_bytes())
    cfg=test["effectiveProtocol"]
    _, values=prior["ast"]["catalogue"](native["historical"]/"gaia-47tuc.csv",cfg)
    inputs=json.loads((base/"inputs.json").read_bytes())
    findings={}
    for root,meta in inputs["shorts"].items():
        path=previous/"flc"/meta["file"]
        assert sha(path)==meta["sha256"]
        rows={}
        with fits.open(path,memmap=False) as h:
            epoch=Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear
            ra,dec,g,ru=prior["ast"]["sky"](values,epoch)
            for ext in (1,2):
                sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
                wcs=WCS(sci.header,fobj=h)
                pos=np.array(wcs.all_world2pix(ra,dec,0,quiet=True)).T
                ref,observed=common["anchors"](pos,sci,err,dq,g,ru,cfg)
                initial=(np.floor(ref/cfg["tilePx"]).astype(int).sum(axis=1)%2)==0
                fit=common["model"](ref,observed,initial,1,cfg)
                chip=str(sci.header["CCDCHIP"])
                stored=test["astrometry"][root][chip]
                assert abs(fit["p90"]-stored["holdoutP90Px"])<1e-12
                delta=observed[~initial]-ref[~initial]
                raw=float(np.quantile(np.linalg.norm(delta,axis=1),.9))
                rows[chip]=dict(p90ArchivedPx=raw, p90AffinePx=fit["p90"], holdout=len(delta),
                                archivedPass=raw<=threshold, medianResidualXY=np.median(delta,axis=0).tolist(),
                                archivedWcs=sci.header["WCSNAME"])
        findings[root]=rows
    result=dict(inputComparisonSha256=sha(previous_file), maxP90Px=threshold,
                exposures=findings, photometryMeasured=False,scientificClosures=0)
    doc=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    path=base/"riscontro-wcs-archivio.json"
    if verify:
        assert path.read_bytes()==doc
    else:
        with path.open("xb") as f:f.write(doc)
    print(json.dumps({r:{c:[v["p90ArchivedPx"],v["archivedPass"]] for c,v in row.items()}
                      for r,row in findings.items()}))

if __name__=="__main__":
    main()
