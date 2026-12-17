"""Account for the failed independent Omega Centauri anchor check without changing its cuts."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
run=run_path(str(base/"verifica-carica-omega-uvis.py"))
p=run["prior"]
np,fits,WCS,Time=(p[key] for key in ("np","fits","WCS","Time"))
astro=p["astro"]

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def explain(sci,err,dq,guess,cfg):
    x,y=(int(round(v)) for v in guess)
    if not (8<=x<sci.shape[1]-8 and 8<=y<sci.shape[0]-8):
        return "roundedOutside"
    region=np.s_[y-8:y+9,x-8:x+9]
    z,e,q=(np.asarray(a.section[region]) for a in (sci,err,dq))
    yy,xx=np.mgrid[-8:9,-8:9]
    dist=xx**2+yy**2
    usable=np.isin(q,[0,64])&np.isfinite(z)&np.isfinite(e)&(e>0)
    search=dist<=cfg["maximumAnchorSearchPx"]**2
    sky=(dist>=36)&usable
    if sky.sum()<20:
        return "skyUnavailable"
    a,b=np.unravel_index(np.argmax(np.where(search&np.isfinite(z),z,-np.inf)),z.shape)
    inner=(np.abs(yy-yy[a,b])<=1)&(np.abs(xx-xx[a,b])<=1)
    if not usable[inner].all():
        return "dqOrNumericPeak"
    return "lowSnr"

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    before=base/"riscontro-carica-omega-uvis-f814w.json"
    report=json.loads(before.read_bytes())
    guide=report["effectiveProtocol"]
    _, values=p["ast"]["catalogue"](base/"gaia-uvis.csv",guide)
    geometry=base/"riscontro-impronte-omega12339.json"
    files={r["root"]:r for r in json.loads(geometry.read_bytes())["frames"]}
    frames={}
    for root in run["roots"]:
        exposure=run["load"](base/"flc"/files[root]["leaf"],files[root]["sha256"])
        cfg=dict(guide,anchorGmag=report["longAnchorGmag"]) if root in run["longs"] else guide
        with fits.open(exposure,memmap=False) as h:
            time=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
            ra,dec,mag,ruwe=p["ast"]["sky"](values,time)
            gmin,gmax=cfg["anchorGmag"]
            selected=(mag>=gmin)&(mag<=gmax)&(ruwe<=cfg["maximumRuWe"])
            chip_reports={}
            for ext in (1,2):
                sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
                chip=str(sci.header["CCDCHIP"])
                w=WCS(sci.header,fobj=h)
                sky=np.array(w.all_world2pix(ra,dec,0,quiet=True)).T
                all_pos=sky[np.isfinite(sky).all(axis=1)]
                outcomes=Counter()
                saturated_neighborhood=0
                for point in sky[selected]:
                    x,y=point
                    if not (np.isfinite(point).all() and 8<=x<sci.shape[1]-8 and 8<=y<sci.shape[0]-8):
                        outcomes["outside"]+=1
                        continue
                    if np.count_nonzero(np.sum((all_pos-point)**2,axis=1)<cfg["minimumNeighborSeparationPx"]**2)!=1:
                        outcomes["neighbor"]+=1
                        continue
                    fitted=astro["centroid"](sci,err,dq,point,cfg)
                    if fitted is None:
                        outcome=explain(sci,err,dq,point,cfg)
                        outcomes[outcome]+=1
                        if outcome=="dqOrNumericPeak":
                            cx,cy=map(lambda v:int(round(v)),point)
                            saturated_neighborhood += int(np.any(dq.section[cy-5:cy+6,cx-5:cx+6] & (256|2048)))
                    else:
                        tile=(int(x//cfg["tilePx"])+int(y//cfg["tilePx"]))%2
                        outcomes["holdout" if tile else "train"]+=1
                expected=report["astrometry"][root][chip]
                assert sum(outcomes.values())==int(selected.sum())
                assert outcomes["train"]==expected["train"] and outcomes["holdout"]==expected["holdout"]
                chip_reports[chip]=dict(cutCounts=outcomes, dqFailuresWithSaturationNearPrediction=saturated_neighborhood,
                    archiveWcs=sci.header["WCSNAME"], archiveMatches=sci.header.get("NMATCHES"),
                    candidatesInside=int(selected.sum())-outcomes["outside"])
            frames[root]=chip_reports
    record=dict(originalReportSha256=digest(before),geometrySha256=digest(geometry),cutsUnchanged=True,
                nativePixInsight=False,scientificClosures=0,frames=frames)
    payload=(json.dumps(record,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-diagnosi-ancoraggi-omega.json"
    if verify:
        assert out.read_bytes()==payload
    else:
        with out.open("xb") as f:f.write(payload)
    print(json.dumps(frames))

if __name__=="__main__":
    main()

