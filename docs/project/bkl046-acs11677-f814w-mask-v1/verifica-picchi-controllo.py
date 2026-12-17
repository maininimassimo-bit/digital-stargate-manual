"""Compare the shape and repeatability of masked source peaks with displaced controls."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
source=Path(r"O:\BKL046-ACS11677-F814W-10s-v1")
diag=run_path(str(source/"diagnosi-centroidi-10s.py"))
native,prior=diag["test"],diag["prior"]
np,fits,WCS,Time=(prior[k] for k in ("np","fits","WCS","Time"))
np.seterr(invalid="ignore")
ref_offsets=((0,0),(1.8,0),(-1.8,0),(0,1.8),(0,-1.8))
radius=18
yy,xx=np.mgrid[-radius:radius+1,-radius:radius+1]
r2=yy**2+xx**2

def aperture(row, guess, cfg):
    """Read the peak after excluding DQ bits other than 4096 in memory."""
    x,y=np.rint(guess).astype(int)
    ny,nx=row["sci"].shape
    if not radius<=x<nx-radius or not radius<=y<ny-radius:
        return None
    window=np.s_[y-radius:y+radius+1,x-radius:x+radius+1]
    z,e,q=(np.asarray(row[k].section[window]) for k in ("sci","err","dq"))
    q=np.asarray(q,dtype=np.uint16)
    good=np.isin(q&0xEFFF,[0,64])&np.isfinite(z)&np.isfinite(e)&(e>0)
    sky=(r2>=100)&(r2<=225)&good
    if int(sky.sum())<100:
        return None
    search=r2<=cfg["maximumAnchorSearchPx"]**2
    a,b=np.unravel_index(np.argmax(np.where(search&np.isfinite(z),z,-np.inf)),z.shape)
    core=(yy-yy[a,b])**2+(xx-xx[a,b])**2<=9
    peak=(np.abs(yy-yy[a,b])<=1)&(np.abs(xx-xx[a,b])<=1)
    if not good[core].all() or not good[peak].all():
        return None
    background=np.median(z[sky])
    s=z[peak]-background
    if float(s.sum())/float(np.linalg.norm(e[peak]))<cfg["minimumAnchorSNR"]:
        return None
    w=np.maximum(s,0)
    centroid=np.array((x+np.average(xx[peak],weights=w),y+np.average(yy[peak],weights=w)))
    if np.linalg.norm(centroid-guess)>cfg["centreMaxResidualPx"]:
        return None
    pam=row["pam"][window]
    signal=float(np.sum(((z-background)*pam)[core]))
    if signal<=0:
        return None
    return dict(signal=signal, flagged=bool(np.any((q[peak]&4096)!=0)))

def measure(candidates, values, cfg, old):
    result={}
    hashes=json.loads((prior["pam_base"]/"protocollo.json").read_bytes())["files"]
    pams={}
    for chip in (1,2):
        p=prior["pam_base"]/f"wfc{chip}_newpam.fits"
        pams[chip]=fits.getdata(native["load"](p,hashes[p.name]))
    for root in sorted(native["shorts"]):
        meta=native["files"][root]
        p=native["load"](source/"flc"/meta["file"],meta["sha256"])
        with fits.open(p,memmap=False) as h:
            utc=h[0].header["EXPSTART"]
            epoch=float(Time(utc,format="mjd",scale="utc").tcb.jyear)
            ra,dec,_,_=prior["ast"]["sky"](values[candidates],epoch)
            stores=[{} for _ in ref_offsets]
            for ext in (1,2):
                sci,err,dq=(h[k,ext] for k in ("SCI","ERR","DQ"))
                chip=sci.header["CCDCHIP"]
                wcs=WCS(sci.header,fobj=h)
                fit=np.array(old["astrometry"][root][str(chip)]["affineDeltaCoefficients"])
                row=dict(sci=sci,err=err,dq=dq,pam=pams[chip])
                for k,(east,north) in enumerate(ref_offsets):
                    offset_ra=ra+east/(3600*np.cos(np.deg2rad(dec)))
                    offset_dec=dec+north/3600
                    pos=np.array(wcs.all_world2pix(offset_ra,offset_dec,0,quiet=True)).T
                    ok=np.isfinite(pos).all(axis=1)
                    pos[ok]+=prior["astro"]["design"](pos[ok]) @ fit
                    for n in np.flatnonzero(ok):
                        measurable=aperture(row,pos[n],cfg)
                        if measurable:
                            assert n not in stores[k]
                            stores[k][n]=measurable
            result[root]=stores
    return result

def summarize(result, selected):
    report=[]
    for k, offset in enumerate(ref_offsets):
        positions=[]
        for i, sid in enumerate(selected):
            rows=[exp[k][i] for exp in result.values() if i in exp[k]]
            if len(rows)<3:
                continue
            vals=[r["signal"] for r in rows]
            spread=100*(max(vals)-min(vals))/np.median(vals)
            positions.append(dict(source=str(sid), exposures=len(rows),
                                  allFlagged=all(r["flagged"] for r in rows),spreadPct=float(spread)))
        report.append(dict(offsetArcsec=offset,threeOrMore=len(positions),
                           allPeaksFlagged=sum(r["allFlagged"] for r in positions),
                           stable15Pct=sum(r["spreadPct"]<=15 for r in positions),details=positions))
    return report

def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    origin=diag["source"]
    old=json.loads(origin.read_bytes())
    cfg=old["effectiveProtocol"]
    ids,values=prior["ast"]["catalogue"](native["historical"]/"gaia-47tuc.csv",cfg)
    selected=sorted({int(r["gaiaDR3"]) for r in old["trials"] if r["status"]=="SHORT_CENTRE_NOT_VERIFIED"})
    use=np.searchsorted(ids,selected)
    assert ids[use].tolist()==selected
    result=measure(use,values,cfg,old)
    rows=summarize(result,selected)
    report=dict(frozenTrialSha256=native["digest"](origin), sources=len(selected), diagnosticAperturePx=3,
                shiftsArcsec=ref_offsets, clear4096ForDiagnosticOnly=True, stableLimitPct=15,
                counts=rows, empiricalPhotometricValidation=False, scientificClosures=0)
    payload=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    path=base/"riscontro-picchi-controllo.json"
    if verify:
        assert path.read_bytes()==payload
    else:
        with path.open("xb") as f:f.write(payload)
    print(json.dumps([{k:v for k,v in r.items() if k!="details"} for r in rows]))

if __name__=="__main__":
    main()
